from typing import Annotated

import openai
from fastapi import Depends, FastAPI, HTTPException

from app import db, llm
from app.models import Invoice, InvoiceAnalysis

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
