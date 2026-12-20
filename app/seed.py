import asyncio
from app.core.database import db, create_indexes
from app.core.security import get_password_hash


async def seed_data() -> None:
    print("Membuat index & mengisi data awal ke db_retailku...")
    await create_indexes()

    users_data = [
        {
            "username": "admin",
            "full_name": "Admin RetailKu",
            "hashed_password": get_password_hash("AdminRetail#2026"),
            "role": "admin",
            "is_active": True,
        },
        {
            "username": "manager1",
            "full_name": "Manager Toko",
            "hashed_password": get_password_hash("ManagerRetail#2026"),
            "role": "manager",
            "is_active": True,
        },
        {
            "username": "kasir1",
            "full_name": "Kasir Utama",
            "hashed_password": get_password_hash("KasirRetail#2026"),
            "role": "kasir",
            "is_active": True,
        },
        {
            "username": "gudang1",
            "full_name": "Staf Gudang",
            "hashed_password": get_password_hash("GudangRetail#2026"),
            "role": "gudang",
            "is_active": True,
        },
    ]

    for user in users_data:
        await db.users.update_one(
            {"username": user["username"]},
            {"$set": user},
            upsert=True,
        )
    print("4 akun user (admin, manager1, kasir1, gudang1) berhasil masuk ke koleksi 'users'!")

    products_data = [
        {"sku": "BRG-001", "name": "Aqua Botol 600ml", "category": "Minuman", "price": 4000, "stock": 100, "is_active": True},
        {"sku": "BRG-002", "name": "Indomie Goreng Original", "category": "Makanan", "price": 3500, "stock": 150, "is_active": True},
        {"sku": "BRG-003", "name": "Ultra Milk Cokelat 250ml", "category": "Minuman", "price": 7500, "stock": 80, "is_active": True},
        {"sku": "BRG-004", "name": "Chitato Sapi Panggang 68g", "category": "Snack", "price": 11500, "stock": 50, "is_active": True},
    ]

    for prod in products_data:
        await db.products.update_one(
            {"sku": prod["sku"]},
            {"$set": prod},
            upsert=True,
        )
    print("4 produk awal berhasil masuk ke koleksi 'products'!")


if __name__ == "__main__":
    asyncio.run(seed_data())