from fastapi import APIRouter, HTTPException
from app.services.order_repository import OrderRepository
 

router = APIRouter(
    prefix="/orders",
    tags=["orders"]
)

order_repository = OrderRepository()

@router.get("/{order_id}")
def get_order(order_id: str, customer_email: str):
    order = order_repository.get_order_for_customer(
        email=customer_email,
        order_id=order_id
        )
    
    if order is None:
        raise HTTPException(
            status_code= 404,
            detail= "Order not found or does not belong to this customer." 
        )
    
    return order
