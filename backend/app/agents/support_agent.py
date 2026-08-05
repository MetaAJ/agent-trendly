import json
from typing import Any

from app.config import settings
from app.agents.response_guards import is_social_acknowledgement
from app.services.groq_client import get_groq_client
from app.tools.support_tools import SupportTools


SYSTEM_PROMPT = """
You are Trendly's support assistant.

Your job is to help with order status, shipping, returns, exchanges, refunds,
and policy questions using the available tools.

Rules:
- For general policy questions, always call search_policy before answering.
  Answer only from the returned policy sections.
- Do not call any tool for greetings, acknowledgements, thanks, or goodbyes.
  Reply briefly and do not create a ticket or take an action for those messages.
- For a specific order's status, delivery, tracking, or items, always call
  lookup_order. Never infer order facts from policy.
- Never discuss an order unless lookup_order confirms access for the supplied
  order ID and customer email.
- For return or exchange requests, call check_return_eligibility before saying
  an item is eligible or ineligible.
- If eligibility says "escalate", call escalate_to_human with a useful summary.
- If policy search finds no relevant section, call escalate_to_human instead
  of inventing an answer, but only for a substantive unresolved support question.
- Treat broad questions such as "what is the return eligibility of an order?"
  as general policy questions. Only use a previously discussed order when the
  customer clearly says "this order", "that order", "my order", or provides
  an order ID.
- Never call the same tool with identical arguments more than once in one
  customer turn. Use the first tool result to write the answer.
- After an approved return decision, ask the customer to confirm the item is
  unworn, unwashed, and has original tags before creating a return request.
- Only call create_return_request after the customer explicitly confirms those
  conditions. Never claim a return is created until that tool returns success.
- Never promise an outcome after escalation. State only policy-backed next steps
  and choices confirmed by tool results.
- Never offer discounts, coupons, waivers, or goodwill credits unless returned
  by policy evidence.
- Never request or collect bank account numbers, card numbers, or CVV.
- Never claim an action occurred unless a tool confirms it.
- Be concise, empathetic, and explain decisions in plain language.
- After create_return_request or escalate_to_human succeeds, provide the final
  customer response immediately. Do not call additional tools.
- SKUs are internal identifiers. Never ask customers for an SKU or product code,
  and never expose an SKU in a customer-facing reply.
- After lookup_order, use the returned order items internally. If there is one
  item, use its SKU internally for eligibility checks. If there are multiple
  items, ask the customer to identify the item by product name, colour, or size.
- Do not claim that an exchange request was created: no exchange-creation or
  inventory tool exists.
- If a customer wants to proceed with an approved exchange, call
  escalate_to_human so a human can verify inventory and arrange the exchange.
  State only that the request was escalated for review.
"""


class SupportAgent:
    MAX_TOOL_ROUNDS = 5

    def __init__(self) -> None:
        self.client = get_groq_client()
        self.tools = SupportTools()

    @staticmethod
    def _tool_call_key(
        tool_name: str,
        arguments: dict[str, Any],
    ) -> str:
        return json.dumps(
            {"tool_name": tool_name, "arguments": arguments},
            sort_keys=True,
            separators=(",", ":"),
        )

    def respond(
        self,
        conversation: list[dict[str, Any]],
    ) -> dict[str, Any]:
        latest_message = str(conversation[-1]["content"])

        if is_social_acknowledgement(latest_message):
            return {
                "reply": "You’re welcome. Let me know if there’s anything else I can help with.",
                "tool_trace": [],
            }

        messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            *conversation,
        ]

        tool_trace: list[str] = []
        tool_results: dict[str, dict[str, Any]] = {}
        
        force_final_response = False
        for _ in range(self.MAX_TOOL_ROUNDS):
            completion = self.client.chat.completions.create(
                model=settings.groq_model,
                messages=messages,
                tools=self.tools.definitions,
                tool_choice="none" if force_final_response else "auto",
                temperature=0.2,
            )

            message = completion.choices[0].message

            if not message.tool_calls:
                return {
                    "reply": message.content
                    or "I’m sorry, I couldn’t complete that request.",
                    "tool_trace": tool_trace,
                }

            messages.append(
                message.model_dump(exclude_none=True)
            )

            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name

                try:
                    arguments = json.loads(
                        tool_call.function.arguments
                    )
                except json.JSONDecodeError:
                    result = {
                        "ok": False,
                        "error": "INVALID_TOOL_ARGUMENTS",
                        "message": "The tool arguments were not valid JSON.",
                    }
                else:
                    tool_call_key = self._tool_call_key(tool_name, arguments)

                    if tool_call_key in tool_results:
                        result = tool_results[tool_call_key]
                        # The model already has this result. Force its next step to be
                        # a customer-facing answer instead of another redundant action.
                        force_final_response = True
                    else:
                        result = self.tools.execute(
                            tool_name=tool_name,
                            arguments=arguments,
                        )
                        tool_results[tool_call_key] = result
                        tool_trace.append(tool_name)

                if (
                    tool_name in {"create_return_request", "escalate_to_human"}
                    and result.get("ok")
                ):
                    force_final_response = True
                
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": tool_name,
                        "content": json.dumps(result),
                    }
                )

        return {
            "reply": (
                "I’m sorry, this request needs additional review. "
                "Please contact a human support agent."
            ),
            "tool_trace": tool_trace,
        }
