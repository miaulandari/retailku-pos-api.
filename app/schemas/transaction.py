from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class CartItemInput(BaseModel):
    sku: str = Field(..., examples=["BRG-001"])
    quantity: int = Field(..., gt=0, examples=[2])


class TransactionCreate(BaseModel):
    cashier_name: str = Field(..., min_length=2, max_length=80, examples=["Budi Santoso"])
    payment_method: Literal["CASH", "QRIS", "DEBIT"] = Field(..., examples=["CASH"])
    amount_paid: float = Field(..., gt=0, examples=[50000])
    items: list[CartItemInput] = Field(..., min_length=1)


class TransactionItemDetail(BaseModel):
    product_id: str
    sku: str
    name: str
    unit_price: float
    quantity: int
    subtotal: float


class TransactionResponse(BaseModel):
    id: str
    invoice_number: str
    cashier_name: str
    payment_method: str
    items: list[TransactionItemDetail]
    total_amount: float
    amount_paid: float
    change_amount: float
    created_at: datetime