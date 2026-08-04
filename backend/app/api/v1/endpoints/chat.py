import logging
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from openai import RateLimitError

from app.agents.support_agent import SupportAgent
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.conversation_store import ConversationStore


router = APIRouter(
    prefix="/chat",
    tags=["chat"],
)

logger = logging.getLogger(__name__)

agent = SupportAgent()
conversation_store = ConversationStore()


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    conversation_id = request.conversation_id or str(uuid4())

    history = conversation_store.get_messages(
        conversation_id,
    )

    conversation = [
        *history,
        {
            "role": "user",
            "content": request.message,
        },
    ]

    try:
        result = agent.respond(conversation)
    except RateLimitError as error:
        logger.warning("Groq rate limit reached: %s", error)
        raise HTTPException(
            status_code=429,
            detail="The support assistant is busy. Please try again in a moment.",
        ) from error
    except Exception as error:
        logger.exception("Support assistant request failed")
        raise HTTPException(
            status_code=503,
            detail="The support assistant is temporarily unavailable.",
        ) from error

    conversation_store.append_message(
        conversation_id,
        role="user",
        content=request.message,
    )

    conversation_store.append_message(
        conversation_id,
        role="assistant",
        content=result["reply"],
    )

    return ChatResponse(
        conversation_id=conversation_id,
        reply=result["reply"],
        tool_trace=result["tool_trace"],
    )
