from pydantic import BaseModel, Field


class ProductCreate(BaseModel):
    sku: str = Field(..., min_length=2, max_length=32)
    name: str = Field(..., min_length=2, max_length=120)
    category: str = Field(..., min_length=2, max_length=60)
    unit_price: float = Field(..., gt=0)
    stock_qty: int = Field(default=0, ge=0)


class StockAdjustment(BaseModel):
    delta: int = Field(..., description="Positive for restock, negative for dispatch")


class ProductOut(BaseModel):
    id: int
    sku: str
    name: str
    category: str
    unit_price: float
    stock_qty: int
    active: bool
