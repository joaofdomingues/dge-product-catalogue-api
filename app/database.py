import sqlite3
from contextlib import contextmanager

DEFAULT_DB_PATH = "catalogue.db"


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sku TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                unit_price REAL NOT NULL CHECK (unit_price > 0),
                stock_qty INTEGER NOT NULL CHECK (stock_qty >= 0),
                active INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        conn.commit()


@contextmanager
def get_connection(db_path: str = DEFAULT_DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()
