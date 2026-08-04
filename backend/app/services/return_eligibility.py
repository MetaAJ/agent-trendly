from datetime import date, timedelta
from typing import Any
from app.schemas.eligibility_decision import RequestType, DecisionType, EligibilityDecision


class ReturnEligibilityService:
    NON_RETURNABLE_CATEGORIES = {
        "innerwear",
        "socks",
        "jewellery",
        "beauty",
        "fragrance",
        "products",
        "face mask",
        "face masks",
        "gift card",
        "gift cards"
    }
    
    
    def _find_item(self, sku: str, order: dict[str, Any]):
        for item in order["items"]:
            if item["sku"].upper() == sku.upper():
                return item
        raise ValueError("Item SKU not found in order")
        
    
    def _get_stop_conditions(self, order: dict[str, Any], request_type: RequestType) -> EligibilityDecision | None: 
        status = order["status"]   
            
        if status == "cancelled":
            return EligibilityDecision(
                request_type=request_type,
                decision=DecisionType.DECLINE,
                reason="This order has been cancelled, so a return cannot be raised.",
                policy_sections=["2.6 Cancelled orders"],
                requirements=[],
            )
        
        if status == "lost_in_transit":
            return EligibilityDecision(
                request_type=request_type,
                decision=DecisionType.ESCALATE,
                reason=(
                    "This parcel is marked as lost in transit."
                    "Lost parcel claims must be handled by a human support agent."
                ),
                policy_sections=["1.6 Lost parcels"],
                requirements=[],
            )
        
        if status != "delivered":
            return EligibilityDecision(
                request_type=request_type,
                decision=DecisionType.DECLINE,
                reason=(
                    "This item has not been delivered yet, so it is not currently "
                    "eligible for a return or exchange."
                ),
                policy_sections=["2.1 Return window"],
                requirements=[],
            )
        
        return None
        
        
    def _get_return_deadline(self, order: dict[str, Any]):
        delivered_at = order["delivered_at"]
        
        if not delivered_at:
            raise ValueError("Delivered orders must include a delivery date.")
        
        delivery_date = date.fromisoformat(delivered_at.split("T")[0])
        return delivery_date + timedelta(days=30)
    
    
    def _get_item_requirements(self, item: dict[str, Any]) -> list[str]:
        requirements = [
            "Item must be unworn and unwashed.",
            "Original tags must be attached.",
            "Original packaging must be included where provided.",
        ]

        if item["category"].lower() == "footwear":
            requirements.append(
                "Original shoe box is required; returns without it incur a ₹300 deduction."
            )

        return requirements
    
    
    def evaluate(
        self,
        order: dict[str, Any],
        sku: str,
        request_type: RequestType,
        as_of_date: date | None = None
    ) -> EligibilityDecision:
        
        evaluation_date = date.today() if as_of_date is None else as_of_date
        
        item = self._find_item(sku, order)
        
        stop_condition = self._get_stop_conditions(order, request_type)
        if stop_condition is not None:
            return stop_condition

        return_deadline = self._get_return_deadline(order)
        if evaluation_date > return_deadline:
            policy_section = (
                "2.1 Return Window"
                if request_type == RequestType.RETURN
                else "4.2 Window"
            )
        
            return EligibilityDecision(
                request_type=request_type,
                decision=DecisionType.DECLINE,
                reason=(
                    f"The {request_type.value} window ended on "
                    f"{return_deadline.isoformat()}."
                ),
                policy_sections=[policy_section],
                requirements=[],
                return_deadline=return_deadline,
            )
        
        category = item["category"].lower()
        if category in self.NON_RETURNABLE_CATEGORIES:
            return EligibilityDecision(
                request_type=request_type,
                decision=DecisionType.DECLINE,
                reason=(
                    f'The {item["name"]} falls in the {category} category, '
                    f'which is not eligible for a return or exchange.'
                ),
                policy_sections=["2.3 Non-returnable categories"],
                requirements=[],
                return_deadline=return_deadline,
            )
        
        if item.get("final_sale") and request_type == RequestType.RETURN:
            return EligibilityDecision(
                request_type=request_type,
                decision=DecisionType.DECLINE,
                reason=(
                    "This item is marked final sale. It cannot be returned for a "
                    "refund or store credit, but it may be eligible for a size exchange."
                ),
                policy_sections=["2.4 Final sale items"],
                requirements=[],
                return_deadline=return_deadline,
            )
        
        if request_type == RequestType.EXCHANGE:
            return EligibilityDecision(
                request_type=request_type,
                decision=DecisionType.APPROVE,
                reason=(
                    "This item is eligible for a size exchange, subject to the "
                    "requested size being available."
                ),
                policy_sections=["4.1 Scope", "4.2 Window"],
                requirements=[
                    *self._get_item_requirements(item),
                    "Only size exchanges are supported.",
                    "The requested size must be available.",
                    "Only one exchange is permitted per item.",
                ],
                return_deadline=return_deadline,
            )
        
        policy_sections = ["2.1 Return window", "2.2 Condition"]

        if item["category"].lower() == "footwear":
            policy_sections.append("2.5 Footwear")

        return EligibilityDecision(
            request_type=request_type,
            decision=DecisionType.APPROVE,
            reason="This item is eligible for return within the policy window.",
            policy_sections=policy_sections,
            requirements=self._get_item_requirements(item),
            return_deadline=return_deadline,
        )
                
                
