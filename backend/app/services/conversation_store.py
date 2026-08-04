from threading import Lock
from typing import Any


class ConversationStore:
    def __init__(self) -> None:
        self._conversations: dict[str, list[dict[str, Any]]] = {}
        self._lock = Lock()

    def get_messages(
        self,
        conversation_id: str,
    ) -> list[dict[str, Any]]:
        with self._lock:
            return list(
                self._conversations.get(conversation_id, [])
            )

    def append_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
    ) -> None:
        with self._lock:
            self._conversations.setdefault(
                conversation_id,
                [],
            ).append(
                {
                    "role": role,
                    "content": content,
                }
            )
            
