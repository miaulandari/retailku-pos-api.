from fastapi import APIRouter, Depends, HTTPException, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.core.database import get_database
from app.repositories.product_repo import ProductRepository
from app.schemas.product import ProductCreate, ProductResponse, ProductUpdate

router = APIRouter(prefix="/products", tags=["Products (Katalog & Stok)"])


def get_repo(db: AsyncIOMotorDatabase = Depends(get_database)) -> ProductRepository:
    return ProductRepository(db)


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(payload: ProductCreate, repo: ProductRepository = Depends(get_repo)):
    try:
        return await repo.create(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("", response_model=list[ProductResponse])
async def list_products(
    search: str | None = Query(default=None, description="Cari nama produk atau kode SKU"),
    category: str | None = Query(default=None, description="Filter berdasarkan kategori"),
    repo: ProductRepository = Depends(get_repo),
):
    return await repo.get_all(search=search, category=category)


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(product_id: str, repo: ProductRepository = Depends(get_repo)):
    product = await repo.get_by_id(product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Produk tidak ditemukan.")
    return product


@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: str, payload: ProductUpdate, repo: ProductRepository = Depends(get_repo)
):
    product = await repo.update(product_id, payload)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Produk tidak ditemukan.")
    return product


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(product_id: str, repo: ProductRepository = Depends(get_repo)):
    deleted = await repo.delete(product_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Produk tidak ditemukan.")