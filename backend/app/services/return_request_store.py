from datetime import datetime, timezone
from threading import Lock
from typing import Any
import uuid


class ReturnRequestStore:
    def __init__(self) -> None:
        self._requests: dict[tuple[str, str], dict[str, Any]] = {}
        self._lock = Lock()

    def create(
        self,
        order_id: str,
        sku: str,
    ) -> tuple[dict[str, Any], bool]:
        key = (order_id.upper(), sku.upper())

        with self._lock:
            existing_request = self._requests.get(key)

            if existing_request is not None:
                return existing_request, False

            return_request = {
                "return_id": f"RET-{uuid.uuid4().hex[:8].upper()}",
                "order_id": order_id.upper(),
                "sku": sku.upper(),
                "status": "pickup_pending",
                "created_at": datetime.now(timezone.utc).isoformat(),
            }

            self._requests[key] = return_request

            return return_request, True
