import json
from typing import Any
from pathlib import Path

class OrderRepository:
    def __init__(self):
        self.data_file = (
            Path(__file__).resolve().parents[3]
            / "data"
            / "orders.json"
        )
        
    
    def _load_data(self) -> dict[str, Any]:
        with open(self.data_file, "r", encoding='utf-8') as file:
            return json.load(file)
        
    
    def get_order_for_customer(self, email: str, order_id: str):
        data = self._load_data()
        
        customer_id = None
        
        for customer in data["customers"]:
            if customer["email"].lower() == email.lower():
                customer_id = customer["customer_id"]
                break
        
        
        for order in data["orders"]:
            if order["order_id"].upper() != order_id.upper():
                continue
            
            if order["customer_id"] != customer_id:
                return None

            return {
                key: value
                for key, value in order.items()
                if key != "customer_id" and not key.startswith("_")
            }

        return None
            
        