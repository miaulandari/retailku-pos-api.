from datetime import datetime, timezone
import random
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.schemas.transaction import TransactionCreate


def _serialize_transaction(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "invoice_number": doc["invoice_number"],
        "cashier_name": doc["cashier_name"],
        "payment_method": doc["payment_method"],
        "items": doc["items"],
        "total_amount": doc["total_amount"],
        "amount_paid": doc["amount_paid"],
        "change_amount": doc["change_amount"],
        "created_at": doc["created_at"],
    }


class TransactionRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.products = db["products"]
        self.transactions = db["transactions"]

    async def checkout(self, payload: TransactionCreate) -> dict:
        # Gabungkan item jika kasir menginput SKU yang sama lebih dari sekali
        merged_qty: dict[str, int] = {}
        for item in payload.items:
            sku = item.sku.strip().upper()
            merged_qty[sku] = merged_qty.get(sku, 0) + item.quantity

        line_items: list[dict] = []
        total_amount = 0.0

        # Validasi produk aktif (bukan soft delete) dan ketersediaan stok
        for sku, qty in merged_qty.items():
            product = await self.products.find_one({"sku": sku, "is_deleted": {"$ne": True}})
            if not product:
                raise ValueError(f"Produk dengan SKU '{sku}' tidak ditemukan atau sudah dihapus.")
            if product["stock"] < qty:
                raise ValueError(
                    f"Stok '{product['name']}' tidak mencukupi (tersisa {product['stock']}, diminta {qty})."
                )

            subtotal = float(product["price"]) * qty
            total_amount += subtotal
            line_items.append(
                {
                    "product_id": str(product["_id"]),
                    "sku": product["sku"],
                    "name": product["name"],
                    "unit_price": float(product["price"]),
                    "quantity": qty,
                    "subtotal": subtotal,
                }
            )

        if payload.amount_paid < total_amount:
            raise ValueError(
                f"Uang pembayaran kurang. Total belanja Rp{total_amount:,.0f}, dibayar Rp{payload.amount_paid:,.0f}."
            )

        # Kurangi stok secara atomik (dengan rollback otomatis jika ada item yang gagal)
        deducted: list[tuple[str, int]] = []
        for item in line_items:
            res = await self.products.update_one(
                {
                    "sku": item["sku"],
                    "is_deleted": {"$ne": True},
                    "stock": {"$gte": item["quantity"]},
                },
                {
                    "$inc": {"stock": -item["quantity"]},
                    "$set": {"updated_at": datetime.now(timezone.utc)},
                },
            )
            if res.modified_count == 0:
                for prev_sku, prev_qty in deducted:
                    await self.products.update_one(
                        {"sku": prev_sku}, {"$inc": {"stock": prev_qty}}
                    )
                raise ValueError(f"Gagal memotong stok '{item['name']}' karena perubahan stok bersamaan.")
            deducted.append((item["sku"], item["quantity"]))

        now = datetime.now(timezone.utc)
        invoice_number = f"INV-{now.strftime('%Y%m%d-%H%M%S')}-{random.randint(100, 999)}"
        change_amount = payload.amount_paid - total_amount

        doc = {
            "invoice_number": invoice_number,
            "cashier_name": payload.cashier_name.strip(),
            "payment_method": payload.payment_method,
            "items": line_items,
            "total_amount": total_amount,
            "amount_paid": payload.amount_paid,
            "change_amount": change_amount,
            "created_at": now,
        }

        result = await self.transactions.insert_one(doc)
        doc["_id"] = result.inserted_id
        return _serialize_transaction(doc)

    async def get_all(self, limit: int = 50) -> list[dict]:
        cursor = self.transactions.find().sort("created_at", -1).limit(limit)
        docs = await cursor.to_list(length=limit)
        return [_serialize_transaction(doc) for doc in docs]

    async def get_by_invoice(self, invoice_number: str) -> dict | None:
        doc = await self.transactions.find_one({"invoice_number": invoice_number.strip().upper()})
        return _serialize_transaction(doc) if doc else None

    async def get_daily_summary(self) -> dict:
        start_of_day = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        pipeline = [
            {"$match": {"created_at": {"$gte": start_of_day}}},
            {
                "$group": {
                    "_id": None,
                    "total_transactions": {"$sum": 1},
                    "total_revenue": {"$sum": "$total_amount"},
                    "total_items_sold": {"$sum": {"$sum": "$items.quantity"}},
                }
            },
        ]
        result = await self.transactions.aggregate(pipeline).to_list(length=1)
        if not result:
            return {
                "date": start_of_day.strftime("%Y-%m-%d"),
                "total_transactions": 0,
                "total_revenue": 0.0,
                "total_items_sold": 0,
            }
        summary = result[0]
        return {
            "date": start_of_day.strftime("%Y-%m-%d"),
            "total_transactions": summary["total_transactions"],
            "total_revenue": summary["total_revenue"],
            "total_items_sold": summary["total_items_sold"],
        }