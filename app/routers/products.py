from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing import Optional
from bson import ObjectId
from app.core.database import db
from app.core.security import get_current_user, require_roles
from app.schemas.product import ProductCreate, ProductUpdate

router = APIRouter(prefix="/products", tags=["Products"])


def format_product(p: dict) -> dict:
    return {
        "id": str(p["_id"]),
        "sku": p["sku"],
        "name": p["name"],
        "category": p.get("category", "Umum"),
        "price": p["price"],
        "stock": p["stock"],
        "is_active": p.get("is_active", True),
    }


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles(["admin", "manager"]))])
async def create_product(payload: ProductCreate):
    existing = await db.products.find_one({"sku": payload.sku})
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"SKU {payload.sku} sudah terdaftar")

    doc = payload.model_dump()
    doc["is_active"] = True
    res = await db.products.insert_one(doc)
    created = await db.products.find_one({"_id": res.inserted_id})
    return format_product(created)


@router.get("", dependencies=[Depends(get_current_user)])
async def list_products(search: Optional[str] = Query(None)):
    query: dict = {"is_active": {"$ne": False}}
    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"sku": {"$regex": search, "$options": "i"}},
        ]
    products = await db.products.find(query).to_list(200)
    return [format_product(p) for p in products]


@router.get("/{product_id}", dependencies=[Depends(get_current_user)])
async def get_product_detail(product_id: str):
    if not ObjectId.is_valid(product_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Format ID produk tidak valid")
    product = await db.products.find_one({"_id": ObjectId(product_id), "is_active": {"$ne": False}})
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Produk tidak ditemukan")
    return format_product(product)


@router.patch("/{product_id}")
async def update_product(
    product_id: str,
    payload: ProductUpdate,
    current_user: dict = Depends(require_roles(["admin", "manager", "gudang"])),
):
    if not ObjectId.is_valid(product_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Format ID produk tidak valid")

    update_data = {k: v for k, v in payload.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tidak ada field yang dikirim")

    if current_user["role"] == "gudang":
        forbidden_fields = [k for k in update_data.keys() if k != "stock"]
        if forbidden_fields:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Role gudang hanya diizinkan mengubah stok produk",
            )

    res = await db.products.update_one(
        {"_id": ObjectId(product_id), "is_active": {"$ne": False}},
        {"$set": update_data},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Produk tidak ditemukan")

    updated = await db.products.find_one({"_id": ObjectId(product_id)})
    return format_product(updated)


@router.delete("/{product_id}", dependencies=[Depends(require_roles(["admin", "manager"]))])
async def delete_product(product_id: str):
    if not ObjectId.is_valid(product_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Format ID produk tidak valid")

    res = await db.products.update_one(
        {"_id": ObjectId(product_id)},
        {"$set": {"is_active": False}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Produk tidak ditemukan")
    return {"message": "Produk berhasil dinonaktifkan (soft delete)", "id": product_id}