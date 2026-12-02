"""
FastAPI Inventory API — AI Basic Inventory Agent Loop.

Provides endpoints to manage a coffee shop inventory stored in products.csv.
"""

import csv
import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
PRODUCTS_CSV = DATA_DIR / "products.csv"

# Ensure data directory exists
DATA_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Inventory Agent API", version="0.1.0")


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------
class ProductCreate(BaseModel):
    name: str
    quantity: int
    unit: str


class ProductUpdate(BaseModel):
    delta: int


class Product(BaseModel):
    id: int
    name: str
    quantity: int
    unit: str


# ---------------------------------------------------------------------------
# CSV helpers
# ---------------------------------------------------------------------------
def _read_products() -> list[dict]:
    """Read all products from products.csv."""
    if not PRODUCTS_CSV.exists():
        return []
    with PRODUCTS_CSV.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return [
            {
                "id": int(row["id"]),
                "name": row["name"],
                "quantity": int(row["quantity"]),
                "unit": row["unit"],
            }
            for row in reader
        ]


def _write_products(products: list[dict]) -> None:
    """Overwrite products.csv with the full product list."""
    with PRODUCTS_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "name", "quantity", "unit"])
        writer.writeheader()
        writer.writerows(products)


def _next_id(products: list[dict]) -> int:
    """Return the next available product ID."""
    return max((p["id"] for p in products), default=0) + 1


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/inventory", response_model=list[Product])
def list_inventory():
    """Return all inventory products."""
    try:
        return _read_products()
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Inventory data unavailable") from exc


@app.post("/inventory", response_model=Product, status_code=201)
def create_product(payload: ProductCreate):
    """Create a new product."""
    try:
        products = _read_products()
        new_id = _next_id(products)
        product = {
            "id": new_id,
            "name": payload.name,
            "quantity": payload.quantity,
            "unit": payload.unit,
        }
        products.append(product)
        _write_products(products)
        return product
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Inventory data unavailable") from exc


@app.patch("/inventory/{product_id}", response_model=Product)
def update_stock(product_id: int, payload: ProductUpdate):
    """Update product quantity using a positive or negative delta."""
    try:
        products = _read_products()
        product = next((p for p in products if p["id"] == product_id), None)
        if product is None:
            raise HTTPException(status_code=404, detail="Product not found")

        new_qty = product["quantity"] + payload.delta
        if new_qty < 0:
            raise HTTPException(status_code=400, detail="Insufficient inventory")

        product["quantity"] = new_qty
        _write_products(products)
        return product
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Inventory data unavailable") from exc


@app.get("/inventory/alerts", response_model=list[Product])
def low_stock_alerts(threshold: Optional[int] = 10):
    """Return products at or below the given stock threshold."""
    try:
        products = _read_products()
        return [p for p in products if p["quantity"] <= threshold]
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Inventory data unavailable") from exc


@app.get("/health")
def health():
    """Simple health-check endpoint."""
    return {"status": "ok"}