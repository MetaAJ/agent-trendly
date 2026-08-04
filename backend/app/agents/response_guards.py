import re


SOCIAL_ACKNOWLEDGEMENTS = {
    "thanks",
    "thanks so much",
    "thanks for your response",
    "thank you",
    "thank you so much",
    "thank you for your response",
    "thx",
    "got it",
    "okay",
    "ok",
    "great",
    "bye",
    "goodbye",
}


def is_social_acknowledgement(message: str) -> bool:
    """Return true only for messages that cannot require a support action."""
    normalized = re.sub(r"[.!?]+$", "", message.casefold().strip())
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized in SOCIAL_ACKNOWLEDGEMENTS

