from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from typing import Literal

import pytest
from fastapi.testclient import TestClient

from app import db, llm, rules
from app.main import app
from app.models import Invoice, ReplyItem
from fake_llm import fake_llm

MESSAGE = "Hi, we already paid invoice 4.\nPlease contact Sam from now on."


def make_invoice(status: Literal["pending", "paid", "overdue"]) -> Invoice:
    return Invoice(
        id=4,
        vendor="Acme",
        description="Flights",
        amount=Decimal("100.00"),
        currency="USD",
        due_date=date(2027, 1, 1),
        status=status,
    )


@pytest.fixture(autouse=True)
def fake_db(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """No database: invoice 4 exists and is paid."""
    monkeypatch.setattr(
        db, "find_invoice", lambda conn, id: make_invoice("paid") if id == 4 else None
    )
    app.dependency_overrides = {db.get_conn: lambda: None}
    yield
    app.dependency_overrides = {}


def test_reply_is_labelled_then_decided_by_rules() -> None:
    items = [
        {"type": "already_paid", "quote": "we already paid invoice 4"},
        {"type": "new_contact", "quote": "Please contact Sam from now on."},
    ]
    client, requests = fake_llm([{"items": items}])
    app.dependency_overrides[llm.get_client] = lambda: client

    response = TestClient(app).post("/replies/analyze", json={"message": MESSAGE})

    assert response.status_code == 200
    assert response.json() == [
        {**items[0], "action": "Pause reminders (payment found)", "needs_person": False},
        {**items[1], "action": "Review by a person", "needs_person": True},
    ]
    assert len(requests) == 1


@pytest.mark.parametrize(
    "bad",
    [
        {"items": [{"type": "refund", "quote": "we already paid"}]},
        {"items": [{"type": "already_paid", "quote": "words the customer never wrote"}]},
        {"items": []},
    ],
    ids=["unknown type", "invented quote", "no items"],
)
def test_bad_output_twice_is_an_error(bad: object) -> None:
    client, requests = fake_llm([bad, bad])
    app.dependency_overrides[llm.get_client] = lambda: client

    response = TestClient(app).post("/replies/analyze", json={"message": MESSAGE})

    assert response.status_code == 502
    assert len(requests) == 2


@pytest.mark.parametrize(
    ("type_", "invoice", "needs_person"),
    [
        ("already_paid", make_invoice("paid"), False),
        ("already_paid", make_invoice("pending"), True),
        ("already_paid", None, True),
        ("dispute", make_invoice("paid"), True),
        ("new_contact", make_invoice("paid"), True),
        ("promise_to_pay", make_invoice("paid"), True),
        ("resend_invoice", make_invoice("paid"), True),
        ("other", make_invoice("paid"), True),
    ],
)
def test_only_a_found_payment_skips_the_person(
    type_: str, invoice: Invoice | None, needs_person: bool
) -> None:
    item = ReplyItem.model_validate({"type": type_, "quote": "x"})
    decision = rules.decide(item, invoice)
    assert decision.needs_person is needs_person
    assert decision.action.startswith("Pause reminders") is (type_ == "already_paid")


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("We paid invoice 4.", 4),
        ("Invoice #4 is paid, see invoice no. 4", 4),
        ("We already paid", None),
        ("We paid 1130 on 2026-11-30", None),
        ("We paid invoice 4 and 5", None),
        ("We paid invoices 4, 5", None),
        ("We paid invoice 4 and also #5", None),
        ("We paid invoice 4-17", None),
    ],
)
def test_find_invoice_id(message: str, expected: int | None) -> None:
    assert rules.find_invoice_id(message) == expected
