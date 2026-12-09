import os
import tempfile
import time
import pytest
from fastapi.testclient import TestClient
from app.database import init_db
from app.main import app


@pytest.fixture()
def client():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    previous_db = os.environ.get("DGE_DB_PATH")
    os.environ["DGE_DB_PATH"] = path
    init_db(path)
    try:
        with TestClient(app) as c:
            yield c
    finally:
        if previous_db is None:
            os.environ.pop("DGE_DB_PATH", None)
        else:
            os.environ["DGE_DB_PATH"] = previous_db
        if os.path.exists(path):
            for _ in range(10):
                try:
                    os.remove(path)
                    break
                except PermissionError:
                    time.sleep(0.05)


def test_create_and_fetch_product(client):
    res = client.post(
        "/products",
        json={"sku": "DGE-101", "name": "Industrial Router", "category": "Networking", "unit_price": 149.50, "stock_qty": 25},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["sku"] == "DGE-101"
    assert data["stock_qty"] == 25

    get_res = client.get("/products/DGE-101")
    assert get_res.status_code == 200
    assert get_res.json()["name"] == "Industrial Router"


def test_duplicate_sku_returns_409(client):
    payload = {"sku": "DGE-202", "name": "Barcode Scanner", "category": "Hardware", "unit_price": 89.0, "stock_qty": 10}
    assert client.post("/products", json=payload).status_code == 201
    dup = client.post("/products", json=payload)
    assert dup.status_code == 409


def test_stock_adjustment_and_overdraft_protection(client):
    client.post(
        "/products",
        json={"sku": "DGE-303", "name": "Thermal Label Roll", "category": "Supplies", "unit_price": 12.0, "stock_qty": 5},
    )
    ok = client.patch("/products/DGE-303/stock", json={"delta": -3})
    assert ok.status_code == 200
    assert ok.json()["stock_qty"] == 2

    fail = client.patch("/products/DGE-303/stock", json={"delta": -10})
    assert fail.status_code == 400
