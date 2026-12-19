import asyncio
from datetime import datetime, timezone
from app.core.database import close_mongo_connection, connect_to_mongo, get_database

SAMPLE_PRODUCTS = [
    {
        "sku": "BRG-001",
        "name": "Indomie Goreng Original 85g",
        "category": "Makanan",
        "price": 3500.0,
        "stock": 120,
    },
    {
        "sku": "BRG-002",
        "name": "Aqua Botol 600ml",
        "category": "Minuman",
        "price": 4000.0,
        "stock": 80,
    },
    {
        "sku": "BRG-003",
        "name": "Kopi Kapal Api Special 165g",
        "category": "Minuman",
        "price": 14500.0,
        "stock": 45,
    },
    {
        "sku": "BRG-004",
        "name": "Beras Ramos Setra 5kg",
        "category": "Sembako",
        "price": 74000.0,
        "stock": 25,
    },
    {
        "sku": "BRG-005",
        "name": "Minyak Goreng Bimoli 2L",
        "category": "Sembako",
        "price": 38500.0,
        "stock": 30,
    },
    {
        "sku": "BRG-006",
        "name": "Sabun Mandi Lifebuoy Cair 450ml",
        "category": "Kebutuhan Rumah",
        "price": 24000.0,
        "stock": 40,
    },
]


async def seed_data() -> None:
    await connect_to_mongo()
    db = get_database()
    products_col = db["products"]

    inserted_count = 0
    now = datetime.now(timezone.utc)

    for item in SAMPLE_PRODUCTS:
        exists = await products_col.find_one({"sku": item["sku"]})
        if not exists:
            doc = {**item, "created_at": now, "updated_at": now}
            await products_col.insert_one(doc)
            inserted_count += 1

    print(f"Seeding selesai! {inserted_count} produk baru ditambahkan ke database 'retailku_pos'.")
    await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(seed_data())