import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import sqlite3

app = FastAPI(title="DGE Product Catalogue & Inventory API", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db_path() -> str:
    return os.environ.get("DGE_DB_PATH", "catalogue.db")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str | None = None) -> None:
    target = db_path or get_db_path()
    with sqlite3.connect(target) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                sku TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                unit_price REAL NOT NULL CHECK(unit_price > 0),
                stock_qty INTEGER NOT NULL CHECK(stock_qty >= 0)
            )
            """
        )
        conn.commit()


@app.on_event("startup")
def on_startup() -> None:
    init_db()


class ProductCreate(BaseModel):
    sku: str = Field(..., min_length=2, max_length=32)
    name: str = Field(..., min_length=2, max_length=120)
    category: str = Field(..., min_length=2, max_length=60)
    unit_price: float = Field(..., gt=0)
    stock_qty: int = Field(..., ge=0)


class StockAdjustment(BaseModel):
    delta: int


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/products")
def list_products():
    with get_conn() as conn:
        rows = conn.execute("SELECT sku, name, category, unit_price, stock_qty FROM products ORDER BY sku").fetchall()
        return [dict(r) for r in rows]


@app.post("/products", status_code=201)
def create_product(payload: ProductCreate):
    with get_conn() as conn:
        existing = conn.execute("SELECT sku FROM products WHERE sku = ?", (payload.sku,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail=f"SKU '{payload.sku}' already exists.")
        conn.execute(
            "INSERT INTO products (sku, name, category, unit_price, stock_qty) VALUES (?, ?, ?, ?, ?)",
            (payload.sku, payload.name, payload.category, payload.unit_price, payload.stock_qty),
        )
        conn.commit()
    return payload.model_dump()


@app.get("/products/{sku}")
def get_product(sku: str):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT sku, name, category, unit_price, stock_qty FROM products WHERE sku = ?", (sku,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Product not found.")
        return dict(row)


@app.patch("/products/{sku}/stock")
def adjust_stock(sku: str, payload: StockAdjustment):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT sku, name, category, unit_price, stock_qty FROM products WHERE sku = ?", (sku,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Product not found.")
        new_qty = row["stock_qty"] + payload.delta
        if new_qty < 0:
            raise HTTPException(status_code=400, detail="Insufficient stock for requested adjustment.")
        conn.execute("UPDATE products SET stock_qty = ? WHERE sku = ?", (new_qty, sku))
        conn.commit()
        updated = conn.execute(
            "SELECT sku, name, category, unit_price, stock_qty FROM products WHERE sku = ?", (sku,)
        ).fetchone()
        return dict(updated)
