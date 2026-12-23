from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel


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
