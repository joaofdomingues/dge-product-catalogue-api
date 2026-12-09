import os
import sqlite3
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from app.database import DEFAULT_DB_PATH, get_connection, init_db
from app.schemas import ProductCreate, ProductOut, StockAdjustment

app = FastAPI(title="DGE Product Catalogue API", version="1.0.0")


def _db_path() -> str:
    return os.getenv("DGE_DB_PATH", DEFAULT_DB_PATH)


@app.on_event("startup")
def startup_event() -> None:
    init_db(_db_path())


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


@app.get("/products", response_model=list[ProductOut])
def list_products(
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
) -> list[dict]:
    query = "SELECT id, sku, name, category, unit_price, stock_qty, active FROM products WHERE active = 1"
    params: list = []
    if category:
        query += " AND LOWER(category) = LOWER(?)"
        params.append(category)
    if q:
        query += " AND (LOWER(name) LIKE LOWER(?) OR LOWER(sku) LIKE LOWER(?))"
        params.extend([f"%{q}%", f"%{q}%"])
    query += " ORDER BY sku ASC"

    with get_connection(_db_path()) as conn:
        rows = conn.execute(query, params).fetchall()
    return [{**dict(r), "active": bool(r["active"])} for r in rows]


@app.get("/products/{sku}", response_model=ProductOut)
def get_product(sku: str) -> dict:
    with get_connection(_db_path()) as conn:
        row = conn.execute(
            "SELECT id, sku, name, category, unit_price, stock_qty, active FROM products WHERE sku = ?",
            (sku,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Product '{sku}' not found")
    return {**dict(row), "active": bool(row["active"])}


@app.post("/products", response_model=ProductOut, status_code=201)
def create_product(payload: ProductCreate) -> dict:
    with get_connection(_db_path()) as conn:
        try:
            cur = conn.execute(
                """
                INSERT INTO products (sku, name, category, unit_price, stock_qty)
                VALUES (?, ?, ?, ?, ?)
                """,
                (payload.sku.strip().upper(), payload.name.strip(), payload.category.strip(), payload.unit_price, payload.stock_qty),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail=f"SKU '{payload.sku}' already exists")
        row = conn.execute(
            "SELECT id, sku, name, category, unit_price, stock_qty, active FROM products WHERE id = ?",
            (cur.lastrowid,),
        ).fetchone()
    return {**dict(row), "active": bool(row["active"])}


@app.patch("/products/{sku}/stock", response_model=ProductOut)
def adjust_stock(sku: str, payload: StockAdjustment) -> dict:
    with get_connection(_db_path()) as conn:
        row = conn.execute(
            "SELECT id, sku, name, category, unit_price, stock_qty, active FROM products WHERE sku = ?",
            (sku.upper(),),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Product '{sku}' not found")
        new_qty = row["stock_qty"] + payload.delta
        if new_qty < 0:
            raise HTTPException(status_code=400, detail="Insufficient stock for requested dispatch")
        conn.execute("UPDATE products SET stock_qty = ? WHERE id = ?", (new_qty, row["id"]))
        updated = conn.execute(
            "SELECT id, sku, name, category, unit_price, stock_qty, active FROM products WHERE id = ?",
            (row["id"],),
        ).fetchone()
    return {**dict(updated), "active": bool(updated["active"])}
