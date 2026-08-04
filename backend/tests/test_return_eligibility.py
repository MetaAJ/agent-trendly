import pytest
import json
from datetime import date
from pathlib import Path

from app.schemas.eligibility_decision import DecisionType, RequestType
from app.services.return_eligibility import ReturnEligibilityService


DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "orders.json"


@pytest.fixture
def orders_by_id() -> dict:
    with DATA_FILE.open(encoding="utf-8") as file:
        data = json.load(file)

    return {
        order["order_id"]: order
        for order in data["orders"]
    }


@pytest.fixture
def service() -> ReturnEligibilityService:
    return ReturnEligibilityService()


@pytest.mark.parametrize(
    ("order_id", "sku", "request_type", "expected_decision"),
    [
        ("TR-4530", "TR-KRT-033", RequestType.RETURN, DecisionType.APPROVE),
        ("TR-4523", "TR-JKT-008", RequestType.RETURN, DecisionType.DECLINE),
        ("TR-4527", "TR-EAR-042", RequestType.RETURN, DecisionType.DECLINE),
        ("TR-4528", "TR-SHR-009", RequestType.RETURN, DecisionType.DECLINE),
        ("TR-4528", "TR-SHR-009", RequestType.EXCHANGE, DecisionType.APPROVE),
        ("TR-4526", "TR-BAG-011", RequestType.RETURN, DecisionType.ESCALATE),
        ("TR-4529", "TR-SCF-027", RequestType.RETURN, DecisionType.DECLINE),
    ],
)
def test_eligibility_decisions(
    service: ReturnEligibilityService,
    orders_by_id: dict,
    order_id: str,
    sku: str,
    request_type: RequestType,
    expected_decision: DecisionType,
) -> None:
    decision = service.evaluate(
        order=orders_by_id[order_id],
        sku=sku,
        request_type=request_type,
        as_of_date=date(2026, 8, 4),
    )

    assert decision.decision == expected_decision


def test_return_deadline_is_inclusive(
    service: ReturnEligibilityService,
    orders_by_id: dict,
) -> None:
    decision = service.evaluate(
        order=orders_by_id["TR-4530"],
        sku="TR-KRT-033",
        request_type=RequestType.RETURN,
        as_of_date=date(2026, 8, 25),
    )

    assert decision.decision == DecisionType.APPROVE
    assert decision.return_deadline == date(2026, 8, 25)


def test_invalid_sku_raises_an_error(
    service: ReturnEligibilityService,
    orders_by_id: dict,
) -> None:
    with pytest.raises(ValueError):
        service.evaluate(
            order=orders_by_id["TR-4530"],
            sku="NOT-A-REAL-SKU",
            request_type=RequestType.RETURN,
            as_of_date=date(2026, 8, 4),
        )