from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, ValidationInfo, field_validator


class Invoice(BaseModel):
    id: int
    vendor: str
    description: str
    amount: Decimal
    currency: str
    due_date: date
    status: Literal["pending", "paid", "overdue"]


class InvoiceAnalysis(BaseModel):
    """What the LLM must return. Its JSON schema is sent with the request."""

    summary: str
    category: Literal["software", "office", "legal", "travel", "consulting", "other"]
    needs_review: bool
    review_reasons: list[str]


class ReplyRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)


class ReplyItem(BaseModel):
    type: Literal[
        "already_paid", "dispute", "new_contact", "promise_to_pay", "resend_invoice", "other"
    ]
    quote: str = Field(min_length=1)

    @field_validator("quote")
    @classmethod
    def quote_is_in_message(cls, quote: str, info: ValidationInfo) -> str:
        # llm.analyze_reply passes the customer's message as context. Line breaks and
        # repeated spaces may differ; the words may not.
        if info.context is not None:
            words = " ".join(quote.split())
            if not words or words not in " ".join(info.context["message"].split()):
                raise ValueError("quote is not in the customer's message")
        return quote


class ReplyExtraction(BaseModel):
    """What the LLM must return for a customer reply. It labels text and decides nothing."""

    items: list[ReplyItem] = Field(min_length=1)


class ReplyDecision(ReplyItem):
    """A labelled item plus what app/rules.py decided."""

    action: str
    needs_person: bool


class Contract(BaseModel):
    customer: str
    hourly_rate: Decimal | None  # None when there is no written contract
    terms: str | None
    tax_rate: Decimal
    po_required: bool
    notes: str


class WorkOrder(BaseModel):
    work_order: str
    customer: str
    status: str
    hours: Decimal
    parts: Decimal
    po_number: str | None
    technician_notes: str


class DraftInvoice(BaseModel):
    invoice: str
    work_order: str
    customer: str
    hours: Decimal
    rate: Decimal
    parts: Decimal
    tax: Decimal
    total: Decimal
    terms: str
    po_number: str | None


class Check(BaseModel):
    name: str
    result: Literal["passed", "failed", "needs_dana"]
    invoice_value: str
    expected_value: str


class DraftReview(BaseModel):
    invoice: str
    work_order: str
    customer: str
    total: Decimal
    status: Literal["Ready", "Has a problem", "Needs Dana"]
    checks: list[Check]
    technician_notes: str
    contract_notes: str
