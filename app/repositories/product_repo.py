from datetime import datetime, timezone
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.schemas.product import ProductCreate, ProductUpdate


class ProductRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db["products"]

    @staticmethod
    def _serialize(doc: dict) -> dict:
        doc["id"] = str(doc.pop("_id"))
        return doc

    async def create(self, payload: ProductCreate) -> dict:
        now = datetime.now(timezone.utc)
        doc = {
            **payload.model_dump(),
            "is_deleted": False,
            "deleted_at": None,
            "created_at": now,
            "updated_at": now,
        }
        result = await self.collection.insert_one(doc)
        created = await self.collection.find_one({"_id": result.inserted_id})
        return self._serialize(created)

    async def get_all(self, search: str | None = None, category: str | None = None) -> list[dict]:
        # Hanya tampilkan produk yang belum di-soft delete
        query: dict = {"is_deleted": {"$ne": True}}
        if category:
            query["category"] = category
        if search:
            query["$or"] = [
                {"name": {"$regex": search, "$options": "i"}},
                {"sku": {"$regex": search, "$options": "i"}},
            ]
        cursor = self.collection.find(query).sort("created_at", -1)
        return [self._serialize(doc) async for doc in cursor]

    async def get_by_id(self, product_id: str) -> dict | None:
        if not ObjectId.is_valid(product_id):
            return None
        doc = await self.collection.find_one(
            {"_id": ObjectId(product_id), "is_deleted": {"$ne": True}}
        )
        return self._serialize(doc) if doc else None

    async def get_by_sku(self, sku: str) -> dict | None:
        doc = await self.collection.find_one(
            {"sku": sku, "is_deleted": {"$ne": True}}
        )
        return self._serialize(doc) if doc else None

    async def update(self, product_id: str, payload: ProductUpdate) -> dict | None:
        if not ObjectId.is_valid(product_id):
            return None
        update_data = {k: v for k, v in payload.model_dump().items() if v is not None}
        if not update_data:
            return await self.get_by_id(product_id)

        update_data["updated_at"] = datetime.now(timezone.utc)
        result = await self.collection.update_one(
            {"_id": ObjectId(product_id), "is_deleted": {"$ne": True}},
            {"$set": update_data},
        )
        if result.matched_count == 0:
            return None
        return await self.get_by_id(product_id)

    async def delete(self, product_id: str) -> bool:
        if not ObjectId.is_valid(product_id):
            return False
        now = datetime.now(timezone.utc)
        # Soft Delete: tandai is_deleted = True & catat waktu penghapusan
        result = await self.collection.update_one(
            {"_id": ObjectId(product_id), "is_deleted": {"$ne": True}},
            {"$set": {"is_deleted": True, "deleted_at": now, "updated_at": now}},
        )
        return result.modified_count > 0