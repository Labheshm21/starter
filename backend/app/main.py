from typing import Annotated

import openai
from fastapi import Depends, FastAPI, HTTPException

from app import db, llm, rules
from app.models import Invoice, InvoiceAnalysis, ReplyDecision, ReplyRequest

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
