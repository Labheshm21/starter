from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient

from app import db, llm
from app.main import app
from app.models import Invoice
from fake_llm import fake_llm

INVOICE = Invoice(
    id=1,
    vendor="Acme",
    description="Consulting",
    amount=Decimal("100.00"),
    currency="USD",
    due_date=date(2027, 1, 1),
    status="pending",
)
VALID = {
    "summary": "Consulting from Acme for 100 USD.",
    "category": "consulting",
    "needs_review": True,
    "review_reasons": ["Vague description"],
}


def test_analyze_retries_once_then_returns_validated_output() -> None:
    """Fakes the LLM's HTTP replies, so the real SDK parsing and our retry both run."""
    replies = [{**VALID, "category": "not-a-category"}, VALID]
    client, requests = fake_llm(replies)
    app.dependency_overrides = {
        db.get_invoice: lambda: INVOICE,
        llm.get_client: lambda: client,
    }
    try:
        response = TestClient(app).post("/invoices/1/analyze")
    finally:
        app.dependency_overrides = {}

    assert response.status_code == 200
    assert response.json() == VALID
    assert len(requests) == 2
