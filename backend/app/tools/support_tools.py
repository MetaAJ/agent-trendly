from dataclasses import asdict
from datetime import datetime, timezone
import uuid
from typing import Any

from app.schemas.eligibility_decision import RequestType, DecisionType
from app.services.order_repository import OrderRepository
from app.services.policy_repository import PolicyRepository
from app.services.return_eligibility import ReturnEligibilityService
from app.services.return_request_store import ReturnRequestStore


class SupportTools:
    def __init__(self) -> None:
        self.order_repository = OrderRepository()
        self.policy_repository = PolicyRepository()
        self.return_eligibility_service = ReturnEligibilityService()
        self.return_request_store = ReturnRequestStore()
        

    @property
    def definitions(self) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "lookup_order",
                    "description": (
                        "Look up a specific customer's order, including order status, "
                        "tracking, delivery details, and items. Requires the order ID "
                        "and email used for that order."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "order_id": {
                                "type": "string",
                                "description": "Trendly order ID, for example TR-4530.",
                            },
                            "customer_email": {
                                "type": "string",
                                "description": "Email address used to place the order.",
                            },
                        },
                        "required": ["order_id", "customer_email"],
                        "additionalProperties": False,
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "search_policy",
                    "description": (
                        "Search the provided Trendly policy for general policy questions "
                        "about shipping, returns, exchanges, refunds, pickups, or safety. "
                        "Do not use for facts about a specific customer order."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "A concise policy search query.",
                            },
                        },
                        "required": ["query"],
                        "additionalProperties": False,
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "check_return_eligibility",
                    "description": (
                        "Check whether an item is eligible for a return or size exchange. "
                        "This verifies order ownership and applies deterministic policy rules. "
                        "It does not create a return or exchange."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "order_id": {
                                "type": "string",
                                "description": "Trendly order ID.",
                            },
                            "customer_email": {
                                "type": "string",
                                "description": "Email address used to place the order.",
                            },
                            "sku": {
                                "type": "string",
                                "description": (
                                    "Internal SKU for the item. Select it only from a successful "
                                    "lookup_order result; never ask the customer for it."
                                ),
                            },
                            "request_type": {
                                "type": "string",
                                "enum": ["return", "exchange"],
                                "description": "Whether the customer wants a return or exchange.",
                            },
                        },
                        "required": [
                            "order_id",
                            "customer_email",
                            "sku",
                            "request_type",
                        ],
                        "additionalProperties": False,
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "create_return_request",
                    "description": (
                        "Create a return request only after eligibility is approved and the "
                        "customer explicitly confirms the item is unworn, unwashed, and has "
                        "its original tags. The tool re-checks authorization and eligibility."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "order_id": {
                                "type": "string",
                                "description": "Trendly order ID.",
                            },
                            "customer_email": {
                                "type": "string",
                                "description": "Email address used to place the order.",
                            },
                            "sku": {
                                "type": "string",
                                "description": "SKU of the item being returned.",
                            },
                            "condition_confirmed": {
                                "type": "boolean",
                                "description": (
                                    "True only after the customer confirms the item is unworn, "
                                    "unwashed, and has its original tags."
                                ),
                            },
                        },
                        "required": [
                            "order_id",
                            "customer_email",
                            "sku",
                            "condition_confirmed",
                        ],
                        "additionalProperties": False,
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "escalate_to_human",
                    "description": (
                        "Create a human-support escalation when policy requires human handling "
                        "or the policy does not provide an answer."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "summary": {
                                "type": "string",
                                "description": "A concise, actionable summary for a support agent.",
                            },
                            "reason": {
                                "type": "string",
                                "description": "Why this issue requires human support.",
                            },
                        },
                        "required": ["summary", "reason"],
                        "additionalProperties": False,
                    },
                },
            },
        ]

    def execute(
        self,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        handlers = {
            "lookup_order": self._lookup_order,
            "search_policy": self._search_policy,
            "check_return_eligibility": self._check_return_eligibility,
            "create_return_request": self._create_return_request,
            "escalate_to_human": self._escalate_to_human,
        }

        handler = handlers.get(tool_name)

        if handler is None:
            return {
                "ok": False,
                "error": "UNKNOWN_TOOL",
                "message": f"Tool '{tool_name}' is not available.",
            }

        try:
            return handler(arguments)
        except (KeyError, ValueError) as error:
            return {
                "ok": False,
                "error": "INVALID_TOOL_ARGUMENTS",
                "message": str(error),
            }

    def _lookup_order(
        self,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        order = self.order_repository.get_order_for_customer(
            email=arguments["customer_email"],
            order_id=arguments["order_id"],
        )

        if order is None:
            return {
                "ok": False,
                "error": "ORDER_NOT_FOUND_OR_NOT_AUTHORIZED",
                "message": "Order not found or does not belong to this customer.",
            }

        return {
            "ok": True,
            "order": order,
        }

    def _search_policy(
        self,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        sections = self.policy_repository.search(
            query=arguments["query"],
        )

        return {
            "ok": True,
            "found": bool(sections),
            "sections": [
                asdict(section)
                for section in sections
            ],
        }

    def _check_return_eligibility(
        self,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        order = self.order_repository.get_order_for_customer(
            email=arguments["customer_email"],
            order_id=arguments["order_id"],
        )

        if order is None:
            return {
                "ok": False,
                "error": "ORDER_NOT_FOUND_OR_NOT_AUTHORIZED",
                "message": "Order not found or does not belong to this customer.",
            }

        request_type = RequestType(arguments["request_type"])

        decision = self.return_eligibility_service.evaluate(
            order=order,
            sku=arguments["sku"],
            request_type=request_type,
        )

        return {
            "ok": True,
            "eligibility": decision.model_dump(mode="json"),
        }

    def _create_return_request(
            self,
            arguments: dict[str, Any],
        ) -> dict[str, Any]:
            order = self.order_repository.get_order_for_customer(
                email=arguments["customer_email"],
                order_id=arguments["order_id"],
            )

            if order is None:
                return {
                    "ok": False,
                    "error": "ORDER_NOT_FOUND_OR_NOT_AUTHORIZED",
                    "message": "Order not found or does not belong to this customer.",
                }

            decision = self.return_eligibility_service.evaluate(
                order=order,
                sku=arguments["sku"],
                request_type=RequestType.RETURN,
            )

            if decision.decision != DecisionType.APPROVE:
                return {
                    "ok": False,
                    "error": "RETURN_NOT_ELIGIBLE",
                    "eligibility": decision.model_dump(mode="json"),
                }

            if not arguments["condition_confirmed"]:
                return {
                    "ok": False,
                    "error": "RETURN_CONDITIONS_NOT_CONFIRMED",
                    "message": (
                        "The customer must confirm the item is unworn, unwashed, "
                        "and has its original tags before the return can be created."
                    ),
                }

            return_request, created = self.return_request_store.create(
                order_id=arguments["order_id"],
                sku=arguments["sku"],
            )

            return {
                "ok": True,
                "created": created,
                "return_request": return_request,
            }

    def _escalate_to_human(
        self,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "ok": True,
            "ticket": {
                "ticket_id": f"ESC-{uuid.uuid4().hex[:8].upper()}",
                "status": "created",
                "summary": arguments["summary"],
                "reason": arguments["reason"],
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        }
