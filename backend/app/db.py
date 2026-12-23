import os
from collections.abc import Iterator
from typing import Annotated

import psycopg
from fastapi import Depends, HTTPException
from psycopg.rows import class_row

from app.models import Invoice

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://starter:starter@127.0.0.1:5433/starter"
)

COLUMNS = "id, vendor, description, amount, currency, due_date, status"


def get_conn() -> Iterator[psycopg.Connection]:
    with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
        yield conn


Conn = Annotated[psycopg.Connection, Depends(get_conn)]


def list_invoices(conn: Conn) -> list[Invoice]:
    with conn.cursor(row_factory=class_row(Invoice)) as cur:
        return cur.execute(f"SELECT {COLUMNS} FROM invoices ORDER BY id").fetchall()


def get_invoice(invoice_id: int, conn: Conn) -> Invoice:
    with conn.cursor(row_factory=class_row(Invoice)) as cur:
        invoice = cur.execute(
            f"SELECT {COLUMNS} FROM invoices WHERE id = %s", (invoice_id,)
        ).fetchone()
    if invoice is None:
        raise HTTPException(404, "Invoice not found")
    return invoice
