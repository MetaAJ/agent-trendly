import pytest

from app.agents.response_guards import is_social_acknowledgement


@pytest.mark.parametrize(
    "message",
    [
        "Thanks",
        "thank you!",
        "Thanks for your response",
        "Got it.",
    ],
)
def test_social_acknowledgements_need_no_tool(message: str) -> None:
    assert is_social_acknowledgement(message)


@pytest.mark.parametrize(
    "message",
    [
        "Thanks, when can I return it?",
        "Can I return my order?",
        "What is the return policy?",
    ],
)
def test_support_requests_are_not_treated_as_social_messages(message: str) -> None:
    assert not is_social_acknowledgement(message)

