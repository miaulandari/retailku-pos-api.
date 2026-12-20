from pydantic import BaseModel, Field
from typing import Optional


class ProductCreate(BaseModel):
    sku: str
    name: str
    category: str = "Umum"
    price: float = Field(..., gt=0)
    stock: int = Field(..., ge=0)


class ProductUpdate(BaseModel):
    sku: Optional[str] = None
    name: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = Field(None, gt=0)
    stock: Optional[int] = Field(None, ge=0)