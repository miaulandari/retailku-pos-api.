from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.core.database import close_mongo_connection, connect_to_mongo
from app.routers import products, transactions


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_mongo()
    yield
    await close_mongo_connection()


app = FastAPI(
    title="RetailKu POS API",
    description="Backend Point of Sale (Kasir) berbasis FastAPI & MongoDB",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(products.router, prefix="/api/v1")
app.include_router(transactions.router, prefix="/api/v1")


@app.get("/", tags=["Health Check"])
async def root():
    return {
        "app": "RetailKu POS API",
        "status": "running",
        "docs": "http://127.0.0.1:8000/docs",
    }