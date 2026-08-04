from enum import StrEnum
from pydantic import BaseModel, Field
from datetime import date

class RequestType(StrEnum):
    RETURN = "return"
    EXCHANGE = "exchange"
    

class DecisionType(StrEnum):
    APPROVE = "approve"
    DECLINE = "decline"
    ESCALATE = "escalate"
    

class EligibilityDecision(BaseModel):
    request_type : RequestType
    decision : DecisionType
    reason : str
    policy_sections : list[str] = Field(default_factory=list)
    requirements : list[str]
    return_deadline : date | None = None
    