import json
from datetime import date
from decimal import Decimal

import httpx2
import openai
from fastapi.testclient import TestClient

from app import db, llm
from app.main import app
from app.models import Invoice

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
    requests: list[httpx2.Request] = []

    def fake_llm(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(
            200,
            json={
                "id": "chatcmpl-fake",
                "object": "chat.completion",
                "created": 0,
                "model": llm.MODEL,
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {
                            "role": "assistant",
                            "content": json.dumps(replies[len(requests) - 1]),
                        },
                    }
                ],
            },
        )

    client = openai.OpenAI(
        api_key="fake",
        base_url=llm.BASE_URL,
        timeout=llm.TIMEOUT_SECONDS,
        max_retries=0,
        http_client=openai.DefaultHttpxClient(transport=httpx2.MockTransport(fake_llm)),
    )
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
