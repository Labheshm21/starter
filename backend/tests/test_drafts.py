from decimal import Decimal

import pytest

from app.checks import review_all
from app.models import Contract, DraftInvoice, DraftReview, WorkOrder


def contract(
    customer: str, rate: str | None, terms: str | None, tax: str, po_required: bool = False
) -> Contract:
    return Contract(
        customer=customer,
        hourly_rate=Decimal(rate) if rate else None,
        terms=terms,
        tax_rate=Decimal(tax),
        po_required=po_required,
        notes="",
    )


def job(
    work_order: str,
    customer: str,
    hours: str,
    parts: str,
    notes: str = "",
    status: str = "completed",
    po: str | None = None,
) -> WorkOrder:
    return WorkOrder(
        work_order=work_order,
        customer=customer,
        status=status,
        hours=Decimal(hours),
        parts=Decimal(parts),
        po_number=po,
        technician_notes=notes,
    )


def draft(
    invoice: str,
    work_order: str,
    customer: str,
    hours: str,
    rate: str,
    parts: str,
    tax: str,
    total: str,
    terms: str = "Net 30",
    po: str | None = None,
) -> DraftInvoice:
    return DraftInvoice(
        invoice=invoice,
        work_order=work_order,
        customer=customer,
        hours=Decimal(hours),
        rate=Decimal(rate),
        parts=Decimal(parts),
        tax=Decimal(tax),
        total=Decimal(total),
        terms=terms,
        po_number=po,
    )


OAKVIEW, HARBOR, ELM, SUMMIT = (
    "Oakview Offices",
    "Harbor Clinic",
    "Elm Street Retail",
    "Summit Towers",
)
CONTRACTS = [
    contract(OAKVIEW, "120.00", "Net 45", "0.06", po_required=True),
    contract(HARBOR, "110.00", "Net 30", "0"),
    contract(ELM, "125.00", "Net 30", "0.06"),
    contract(SUMMIT, None, None, "0.06"),
]
NO_CHARGE = "Last 2 hrs were redoing our own earlier repair. Told customer no charge for that part"
JOBS = [
    job("WO-101", OAKVIEW, "6.00", "200.00", po="OV-778"),
    job("WO-102", HARBOR, "4.00", "0.00", "Quarterly maintenance"),
    job("WO-103", ELM, "3.00", "150.00"),
    job("WO-104", SUMMIT, "10.00", "900.00"),
    job("WO-105", ELM, "2.00", "0.00", "No work done. Rescheduling", status="cancelled"),
    job("WO-106", HARBOR, "5.00", "80.00", NO_CHARGE),
]
INV_2 = draft("INV-2", "WO-102", HARBOR, "4.00", "110.00", "0.00", "0.00", "440.00")
DRAFTS = [
    draft("INV-1", "WO-101", OAKVIEW, "8.00", "135.00", "200.00", "0.00", "1280.00"),
    INV_2,
    draft("INV-3", "WO-103", ELM, "3.00", "125.00", "150.00", "31.50", "565.50"),
    draft("INV-4", "WO-104", SUMMIT, "10.00", "140.00", "900.00", "138.00", "2438.00"),
    draft("INV-5", "WO-105", ELM, "2.00", "125.00", "0.00", "15.00", "265.00"),
    draft("INV-6", "WO-106", HARBOR, "5.00", "110.00", "80.00", "0.00", "630.00"),
    INV_2.model_copy(update={"invoice": "INV-7"}),
]

Values = dict[str, tuple[str, str]]


def values(review: DraftReview, result: str) -> Values:
    return {
        check.name: (check.invoice_value, check.expected_value)
        for check in review.checks
        if check.result == result
    }


@pytest.mark.parametrize(
    ("invoice", "status", "failed"),
    [
        (
            "INV-1",
            "Has a problem",
            {
                "Hours": ("8.00", "6.00"),
                "PO": ("none", "OV-778"),
                "Rate": ("135.00", "120.00"),
                "Terms": ("Net 30", "Net 45"),
                "Tax": ("0.00", "76.80"),
                "Expected total": ("1280.00", "975.20"),
            },
        ),
        ("INV-2", "Ready", {}),
        (
            "INV-3",
            "Has a problem",
            {
                "Expected total": ("565.50", "556.50"),
                "Total adds up": ("565.50", "556.50"),
            },
        ),
        ("INV-4", "Needs Dana", {}),
        ("INV-5", "Has a problem", {"Work order status": ("cancelled", "completed")}),
        ("INV-6", "Needs Dana", {}),
        (
            "INV-7",
            "Has a problem",
            {"Billed once": ("Duplicate of INV-2", "one invoice for WO-102")},
        ),
    ],
)
def test_supplied_invoices(invoice: str, status: str, failed: Values) -> None:
    review = next(r for r in review_all(DRAFTS, JOBS, CONTRACTS) if r.invoice == invoice)
    assert review.status == status
    assert values(review, "failed") == failed


def test_no_contract_leaves_the_contract_checks_for_dana() -> None:
    review = review_all([DRAFTS[3]], JOBS, CONTRACTS)[0]
    assert set(values(review, "needs_dana")) == {"PO", "Rate", "Terms", "Tax", "Expected total"}


@pytest.mark.parametrize(
    ("notes", "status"),
    [
        ("Told customer No Charge", "Needs Dana"),
        ("Second visit is free", "Needs Dana"),
        ("Had to redo the seal", "Needs Dana"),
        ("Was redoing our repair", "Needs Dana"),
        ("Covered by warranty", "Needs Dana"),
        ("No work done", "Needs Dana"),
        ("Topped up Freon, cleaned freezer coil", "Ready"),
    ],
)
def test_billing_words_in_notes_need_dana(notes: str, status: str) -> None:
    jobs = [job("WO-102", HARBOR, "4.00", "0.00", notes)]
    review = review_all([INV_2], jobs, CONTRACTS)[0]
    assert review.status == status
    assert review.technician_notes == notes


def test_failed_check_outranks_billing_words() -> None:
    wrong_hours = INV_2.model_copy(update={"hours": Decimal("5.00")})
    jobs = [job("WO-102", HARBOR, "4.00", "0.00", "no charge")]
    assert review_all([wrong_hours], jobs, CONTRACTS)[0].status == "Has a problem"


def test_only_the_later_identical_invoice_is_flagged() -> None:
    first, second = review_all([INV_2, DRAFTS[6]], JOBS, CONTRACTS)
    assert first.status == "Ready"
    assert second.status == "Has a problem"
    assert values(second, "failed")["Billed once"][0] == "Duplicate of INV-2"


def test_different_invoices_for_one_work_order_are_both_flagged() -> None:
    other = INV_2.model_copy(update={"invoice": "INV-8", "terms": "Net 45"})
    first, second = review_all([INV_2, other], JOBS, CONTRACTS)
    assert (first.status, second.status) == ("Has a problem", "Has a problem")
    assert "INV-8" in values(first, "failed")["Billed once"][0]
    assert "INV-2" in values(second, "failed")["Billed once"][0]


def test_customer_must_match_the_work_order() -> None:
    wrong = INV_2.model_copy(update={"customer": ELM})
    review = review_all([wrong], JOBS, CONTRACTS)[0]
    assert values(review, "failed") == {"Customer": (ELM, HARBOR)}


def test_required_po_missing_everywhere_is_a_failure() -> None:
    invoice = draft(
        "INV-9", "WO-9", OAKVIEW, "1.00", "120.00", "0.00", "7.20", "127.20", terms="Net 45"
    )
    review = review_all([invoice], [job("WO-9", OAKVIEW, "1.00", "0.00")], CONTRACTS)[0]
    assert set(values(review, "failed")) == {"PO"}
