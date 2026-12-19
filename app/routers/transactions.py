from fastapi import APIRouter, Depends, HTTPException, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.core.database import get_database
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.transaction import TransactionCreate, TransactionResponse

router = APIRouter(prefix="/transactions", tags=["Transactions (Kasir & Struk)"])


def get_repo(db: AsyncIOMotorDatabase = Depends(get_database)) -> TransactionRepository:
    return TransactionRepository(db)


@router.post("/checkout", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
async def checkout_transaction(
    payload: TransactionCreate, repo: TransactionRepository = Depends(get_repo)
):
    try:
        return await repo.checkout(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("", response_model=list[TransactionResponse])
async def list_transactions(
    limit: int = Query(default=50, ge=1, le=200),
    repo: TransactionRepository = Depends(get_repo),
):
    return await repo.get_all(limit=limit)


@router.get("/summary/daily")
async def get_daily_summary(repo: TransactionRepository = Depends(get_repo)):
    return await repo.get_daily_summary()


@router.get("/{invoice_number}", response_model=TransactionResponse)
async def get_transaction_by_invoice(
    invoice_number: str, repo: TransactionRepository = Depends(get_repo)
):
    trx = await repo.get_by_invoice(invoice_number)
    if not trx:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Nomor invoice tidak ditemukan."
        )
    return trx