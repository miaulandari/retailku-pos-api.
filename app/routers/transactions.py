from fastapi import APIRouter, Depends, HTTPException, Query, status
from datetime import datetime, timezone
import random
from app.core.database import db
from app.core.security import require_roles
from app.schemas.transaction import CheckoutRequest

router = APIRouter(prefix="/transactions", tags=["Transactions"])


def format_tx(tx: dict) -> dict:
    return {
        "id": str(tx["_id"]),
        "invoice_number": tx["invoice_number"],
        "cashier": tx.get("cashier", "unknown"),
        "payment_method": tx["payment_method"],
        "items": tx["items"],
        "total_amount": tx["total_amount"],
        "amount_paid": tx["amount_paid"],
        "change": tx["change"],
        "created_at": tx["created_at"],
    }


@router.post("/checkout", status_code=status.HTTP_201_CREATED)
async def checkout(
    payload: CheckoutRequest,
    current_user: dict = Depends(require_roles(["admin", "kasir"])),
):
    if not payload.items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Keranjang belanja kosong")

    processed_items = []
    total_amount = 0.0

    for item in payload.items:
        product = await db.products.find_one({"sku": item.sku, "is_active": {"$ne": False}})
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Produk SKU '{item.sku}' tidak ditemukan")
        if product["stock"] < item.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Stok '{product['name']}' tidak cukup (tersisa {product['stock']})",
            )

        subtotal = product["price"] * item.quantity
        total_amount += subtotal
        processed_items.append({
            "product_id": str(product["_id"]),
            "sku": product["sku"],
            "name": product["name"],
            "price": product["price"],
            "quantity": item.quantity,
            "subtotal": subtotal,
        })

    if payload.amount_paid < total_amount:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uang pembayaran kurang dari total belanja")

    for item in processed_items:
        await db.products.update_one(
            {"sku": item["sku"]},
            {"$inc": {"stock": -item["quantity"]}},
        )

    now = datetime.now(timezone.utc)
    invoice_number = f"INV-{now.strftime('%Y%m%d')}-{random.randint(1000, 9999)}"

    tx_doc = {
        "invoice_number": invoice_number,
        "cashier": current_user["username"],
        "payment_method": payload.payment_method,
        "items": processed_items,
        "total_amount": total_amount,
        "amount_paid": payload.amount_paid,
        "change": payload.amount_paid - total_amount,
        "created_at": now.isoformat(),
    }
    res = await db.transactions.insert_one(tx_doc)
    created = await db.transactions.find_one({"_id": res.inserted_id})
    return format_tx(created)


@router.get("", dependencies=[Depends(require_roles(["admin", "manager", "kasir"]))])
async def list_transactions(limit: int = Query(20, ge=1, le=100)):
    txs = await db.transactions.find().sort("created_at", -1).to_list(limit)
    return [format_tx(t) for t in txs]


@router.get("/summary/daily", dependencies=[Depends(require_roles(["admin", "manager"]))])
async def daily_summary():
    today_prefix = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    txs = await db.transactions.find({"created_at": {"$regex": f"^{today_prefix}"}}).to_list(1000)

    total_revenue = sum(t["total_amount"] for t in txs)
    total_items = sum(sum(i["quantity"] for i in t["items"]) for t in txs)

    return {
        "date": today_prefix,
        "total_transactions": len(txs),
        "total_items_sold": total_items,
        "total_revenue": total_revenue,
    }


@router.get("/{invoice_number}", dependencies=[Depends(require_roles(["admin", "manager", "kasir"]))])
async def get_invoice_detail(invoice_number: str):
    tx = await db.transactions.find_one({"invoice_number": invoice_number})
    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice tidak ditemukan")
    return format_tx(tx)