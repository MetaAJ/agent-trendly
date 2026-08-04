# Prompt and iteration notes

## System prompt

The agent is instructed to use tools rather than infer operational facts. Its core constraints are:

- Policy questions require `search_policy`, and responses must use retrieved policy evidence.
- Specific order facts require `lookup_order` with an order ID and order-linked email.
- Return or exchange eligibility requires `check_return_eligibility`.
- Human-required cases and policy gaps require `escalate_to_human`.
- The agent may not invent policy, offer unauthorized discounts, collect payment data, or claim an action occurred without tool confirmation.
- After a successful state-changing action, the orchestrator disables further tool calls and asks the model for a final response.

The system prompt lives in `backend/app/agents/support_agent.py`.

## Tool design

The model receives JSON-schema definitions for these local tools:

| Tool | Purpose | Server-side protection |
|---|---|---|
| `lookup_order` | Retrieves status, tracking, and items | Requires matching email and order ID; removes internal fields. |
| `search_policy` | Retrieves policy evidence | Returns only indexed sections from the supplied Markdown file. |
| `check_return_eligibility` | Determines return/exchange eligibility | Rechecks access and runs deterministic policy logic. |
| `create_return_request` | Creates a demo return request | Rechecks eligibility and requires condition confirmation. |
| `escalate_to_human` | Creates a demo escalation ticket | Requires a summary and reason. |

## Iterations made

1. Began with policy and order repositories so model behavior could be grounded in supplied source data.
2. Moved return eligibility into deterministic Python. This avoids date-calculation and final-sale hallucinations that a schema-formatted LLM answer could still make.
3. Added generic order authorization to prevent cross-customer data leakage.
4. Added a policy retriever based on Markdown sections and BM25. The document is small and structured, so this was chosen over a vector database for transparency and deployability.
5. Kept tool traces in API responses for debugging and evaluator review, while intentionally hiding them from the customer-facing UI.
6. Added an idempotent return-request store and an orchestration guard that disables further tool calls after an action succeeds.

## Example behavior

### Policy question

User: “How long does a UPI refund take?”

Expected sequence: `search_policy("UPI refund timeline")` -> answer with the 3-5 business-day policy evidence.

### Return request

User: “I want to return TR-4530. My email is marcus.bell@example.com.”

Expected sequence: `lookup_order` -> `check_return_eligibility` -> agent requests item-condition confirmation -> `create_return_request` after confirmation.

### Lost parcel

User: “TR-4526 is lost. My email is marcus.bell@example.com.”

Expected sequence: `lookup_order` -> `check_return_eligibility` -> `escalate_to_human`.
