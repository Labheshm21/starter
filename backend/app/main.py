from typing import Annotated

import openai
from fastapi import Depends, FastAPI, HTTPException

from app import checks, db, llm, rules
from app.models import (
    Contract,
    DraftInvoice,
    DraftReview,
    Invoice,
    InvoiceAnalysis,
    ReplyDecision,
    ReplyRequest,
    WorkOrder,
)

app = FastAPI(title="Invoices")


@app.get("/invoices")
def list_invoices(
    invoices: Annotated[list[Invoice], Depends(db.list_invoices)],
) -> list[Invoice]:
    return invoices


@app.post("/invoices/{invoice_id}/analyze")
def analyze_invoice(
    invoice: Annotated[Invoice, Depends(db.get_invoice)],
    client: Annotated[openai.OpenAI, Depends(llm.get_client)],
) -> InvoiceAnalysis:
    try:
        return llm.analyze_invoice(client, invoice)
    except llm.LLMError as exc:
        raise HTTPException(502, str(exc)) from exc


@app.post("/replies/analyze")
def analyze_reply(
    request: ReplyRequest,
    conn: db.Conn,
    client: Annotated[openai.OpenAI, Depends(llm.get_client)],
) -> list[ReplyDecision]:
    try:
        extraction = llm.analyze_reply(client, request.message)
    except llm.LLMError as exc:
        raise HTTPException(502, str(exc)) from exc
    invoice_id = rules.find_invoice_id(request.message)
    invoice = db.find_invoice(conn, invoice_id) if invoice_id is not None else None
    return [rules.decide(item, invoice) for item in extraction.items]


@app.get("/drafts")
def review_drafts(
    invoices: Annotated[list[DraftInvoice], Depends(db.list_draft_invoices)],
    work_orders: Annotated[list[WorkOrder], Depends(db.list_work_orders)],
    contracts: Annotated[list[Contract], Depends(db.list_contracts)],
) -> list[DraftReview]:
    return checks.review_all(invoices, work_orders, contracts)
