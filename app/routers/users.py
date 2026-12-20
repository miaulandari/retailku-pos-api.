from fastapi import APIRouter, Depends, HTTPException, status
from bson import ObjectId
from app.core.database import db
from app.core.security import get_password_hash, require_roles
from app.schemas.user import UserCreate, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])


def format_user(u: dict) -> dict:
    return {
        "id": str(u["_id"]),
        "username": u["username"],
        "full_name": u["full_name"],
        "role": u["role"],
        "is_active": u.get("is_active", True),
    }


@router.get("", dependencies=[Depends(require_roles(["admin"]))])
async def list_users():
    users = await db.users.find().to_list(100)
    return [format_user(u) for u in users]


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles(["admin"]))])
async def create_user(payload: UserCreate):
    existing = await db.users.find_one({"username": payload.username})
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username sudah digunakan")

    doc = {
        "username": payload.username,
        "full_name": payload.full_name,
        "hashed_password": get_password_hash(payload.password),
        "role": payload.role,
        "is_active": True,
    }
    res = await db.users.insert_one(doc)
    created = await db.users.find_one({"_id": res.inserted_id})
    return format_user(created)


@router.patch("/{user_id}", dependencies=[Depends(require_roles(["admin"]))])
async def update_user(user_id: str, payload: UserUpdate):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ID user tidak valid")

    update_data = {k: v for k, v in payload.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tidak ada data yang diubah")

    res = await db.users.update_one({"_id": ObjectId(user_id)}, {"$set": update_data})
    if res.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User tidak ditemukan")

    updated = await db.users.find_one({"_id": ObjectId(user_id)})
    return format_user(updated)