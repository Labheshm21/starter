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
