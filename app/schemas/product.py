from datetime import datetime
from pydantic import BaseModel, Field


class ProductCreate(BaseModel):
    sku: str = Field(..., min_length=2, max_length=30, examples=["BRG-001"])
    name: str = Field(..., min_length=2, max_length=120, examples=["Indomie Goreng Original"])
    category: str = Field(..., min_length=2, max_length=50, examples=["Makanan"])
    price: float = Field(..., gt=0, examples=[3500])
    stock: int = Field(..., ge=0, examples=[100])


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    category: str | None = Field(default=None, min_length=2, max_length=50)
    price: float | None = Field(default=None, gt=0)
    stock: int | None = Field(default=None, ge=0)


class ProductResponse(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    price: float
    stock: int
    created_at: datetime
    updated_at: datetime