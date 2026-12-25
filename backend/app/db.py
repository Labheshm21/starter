import os
from collections.abc import Iterator
from typing import Annotated

import psycopg
from fastapi import Depends, HTTPException
from psycopg.rows import class_row

from app.models import Contract, DraftInvoice, Invoice, WorkOrder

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


def find_invoice(conn: psycopg.Connection, invoice_id: int) -> Invoice | None:
    with conn.cursor(row_factory=class_row(Invoice)) as cur:
        return cur.execute(
            f"SELECT {COLUMNS} FROM invoices WHERE id = %s", (invoice_id,)
        ).fetchone()


def get_invoice(invoice_id: int, conn: Conn) -> Invoice:
    invoice = find_invoice(conn, invoice_id)
    if invoice is None:
        raise HTTPException(404, "Invoice not found")
    return invoice


def list_contracts(conn: Conn) -> list[Contract]:
    with conn.cursor(row_factory=class_row(Contract)) as cur:
        return cur.execute(
            "SELECT customer, hourly_rate, terms, tax_rate, po_required, notes FROM contracts"
        ).fetchall()


def list_work_orders(conn: Conn) -> list[WorkOrder]:
    with conn.cursor(row_factory=class_row(WorkOrder)) as cur:
        return cur.execute(
            "SELECT work_order, customer, status, hours, parts, po_number, technician_notes "
            "FROM work_orders"
        ).fetchall()


def list_draft_invoices(conn: Conn) -> list[DraftInvoice]:
    """In the order they were created, which decides which duplicate came first."""
    with conn.cursor(row_factory=class_row(DraftInvoice)) as cur:
        return cur.execute(
            "SELECT invoice, work_order, customer, hours, rate, parts, tax, total, terms, "
            "po_number FROM draft_invoices ORDER BY position"
        ).fetchall()
