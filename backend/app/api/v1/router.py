from fastapi import APIRouter

from app.api.v1.endpoints.chat import router as chat_router
from app.api.v1.endpoints.orders import router as orders_router

api_router = APIRouter()
api_router.include_router(chat_router)
api_router.include_router(orders_router)