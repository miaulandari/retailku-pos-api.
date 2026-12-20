from pydantic import BaseModel, Field
from typing import List


class CheckoutItem(BaseModel):
    sku: str
    quantity: int = Field(..., gt=0)


class CheckoutRequest(BaseModel):
    payment_method: str = "CASH"
    amount_paid: float = Field(..., gt=0)
    items: List[CheckoutItem]