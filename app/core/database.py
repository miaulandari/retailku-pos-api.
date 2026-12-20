from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import settings


class Database:
    client: AsyncIOMotorClient | None = None
    db: AsyncIOMotorDatabase | None = None


db_manager = Database()
client = AsyncIOMotorClient(settings.MONGODB_URL)
db: AsyncIOMotorDatabase = client[settings.DATABASE_NAME]


async def connect_to_mongo() -> None:
    db_manager.client = client
    db_manager.db = db
    await db_manager.db.command("ping")
    await create_indexes()


async def close_mongo_connection() -> None:
    if db_manager.client:
        db_manager.client.close()


def get_database() -> AsyncIOMotorDatabase:
    return db


async def create_indexes() -> None:
    await db["users"].create_index("username", unique=True)
    await db["products"].create_index("sku", unique=True)
    await db["transactions"].create_index("invoice_number", unique=True)
    await db["transactions"].create_index([("created_at", -1)])