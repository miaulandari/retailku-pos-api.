from pydantic import BaseModel, Field
from typing import Optional, Literal

RoleType = Literal["admin", "manager", "kasir", "gudang"]


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3)
    full_name: str
    password: str = Field(..., min_length=6)
    role: RoleType


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[RoleType] = None
    is_active: Optional[bool] = None


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str = Field(..., min_length=6)