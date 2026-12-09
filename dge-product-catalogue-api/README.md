# DGE Product Catalogue & Inventory API (`dge-product-catalogue-api`)

A lightweight, tested REST API built with **Python (FastAPI)** and **SQLite** to manage a product catalogue, category filtering, and internal stock adjustments.

## Features
- **Product Catalogue CRUD:** List products with search and category filters, fetch by SKU, and create new catalogue items.
- **Stock Operations:** Safely adjust stock levels while preventing negative inventory.
- **Validation & Data Integrity:** Enforces unique SKUs, positive prices, and non-negative stock quantities.
- **Automated Testing:** Full `pytest` test suite covering happy paths, edge cases, and HTTP error responses (400, 404, 409).

## Quickstart
```bash
pip install -r requirements.txt
pytest -v
uvicorn app.main:app --reload
```
