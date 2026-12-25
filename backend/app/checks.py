"""Checks draft invoices against their work order and contract. Plain Python, no LLM."""

import re
from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from app.models import Check, Contract, DraftInvoice, DraftReview, WorkOrder

NO_CONTRACT = "no contract to compare with"

# Words in a technician's notes that may change the bill, so Dana has to read them.
BILLING_WORDS = re.compile(
    r"\b(?:no\s+charge|free|redo|redoing|warranty|no\s+work\s+done)\b", re.IGNORECASE
)


def cents(amount: Decimal) -> Decimal:
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compare(name: str, actual: str | Decimal, expected: str | Decimal) -> Check:
    return Check(
        name=name,
        result="passed" if actual == expected else "failed",
        invoice_value=str(actual),
        expected_value=str(expected),
    )


def check_po(invoice: DraftInvoice, work_order: WorkOrder, contract: Contract) -> Check:
    actual = invoice.po_number or "none"
    if not contract.po_required:
        return Check(
            name="PO", result="passed", invoice_value=actual, expected_value="not required"
        )
    if not work_order.po_number:
        # Required but missing on both sides is a failure, not a match.
        return Check(
            name="PO",
            result="failed",
            invoice_value=actual,
            expected_value="required, but the work order has none",
        )
    return compare("PO", actual, work_order.po_number)


def check_contract(
    invoice: DraftInvoice, work_order: WorkOrder, contract: Contract | None
) -> list[Check]:
    if contract is None or contract.hourly_rate is None or contract.terms is None:
        values = {
            "PO": invoice.po_number or "none",
            "Rate": str(invoice.rate),
            "Terms": invoice.terms,
            "Tax": str(invoice.tax),
            "Expected total": str(invoice.total),
        }
        return [
            Check(
                name=name, result="needs_dana", invoice_value=value, expected_value=NO_CONTRACT
            )
            for name, value in values.items()
        ]

    # Tax is checked on the invoice's own labor and parts, so that wrong hours or a wrong
    # rate do not also show up as wrong tax.
    billed = cents(invoice.hours * invoice.rate) + invoice.parts
    expected = cents(work_order.hours * contract.hourly_rate) + work_order.parts
    expected_total = expected + cents(expected * contract.tax_rate)
    return [
        check_po(invoice, work_order, contract),
        compare("Rate", invoice.rate, contract.hourly_rate),
        compare("Terms", invoice.terms, contract.terms),
        compare("Tax", invoice.tax, cents(billed * contract.tax_rate)),
        compare("Expected total", invoice.total, expected_total),
    ]


def check_duplicates(invoice: DraftInvoice, invoices: Sequence[DraftInvoice]) -> Check:
    """invoices is every draft in creation order, including this one."""

    def content(draft: DraftInvoice) -> dict[str, object]:
        return draft.model_dump(exclude={"invoice"})

    same_job = [draft for draft in invoices if draft.work_order == invoice.work_order]
    identical = [draft.invoice for draft in same_job if content(draft) == content(invoice)]
    different = [draft.invoice for draft in same_job if content(draft) != content(invoice)]

    result: Literal["passed", "failed"] = "failed"
    if identical[0] != invoice.invoice:
        found = f"Duplicate of {identical[0]}"
    elif different:
        found = f"Also billed, with different details, by {', '.join(different)}"
    else:
        result, found = "passed", "one invoice"
    return Check(
        name="Billed once",
        result=result,
        invoice_value=found,
        expected_value=f"one invoice for {invoice.work_order}",
    )


def check_notes(work_order: WorkOrder) -> Check:
    words = [match.lower() for match in BILLING_WORDS.findall(work_order.technician_notes)]
    return Check(
        name="Technician's notes",
        result="needs_dana" if words else "passed",
        invoice_value=f"mentions: {', '.join(words)}" if words else "no billing words",
        expected_value="no billing words",
    )


def review(
    invoice: DraftInvoice,
    work_order: WorkOrder,
    contract: Contract | None,
    invoices: Sequence[DraftInvoice],
) -> DraftReview:
    billed_total = cents(invoice.hours * invoice.rate) + invoice.parts + invoice.tax
    checks = [
        compare("Customer", invoice.customer, work_order.customer),
        compare("Work order status", work_order.status, "completed"),
        check_duplicates(invoice, invoices),
        compare("Hours", invoice.hours, work_order.hours),
        compare("Parts", invoice.parts, work_order.parts),
        *check_contract(invoice, work_order, contract),
        compare("Total adds up", invoice.total, billed_total),
        check_notes(work_order),
    ]
    results = {check.result for check in checks}
    status: Literal["Ready", "Has a problem", "Needs Dana"] = "Ready"
    if "failed" in results:
        status = "Has a problem"
    elif "needs_dana" in results:
        status = "Needs Dana"
    return DraftReview(
        invoice=invoice.invoice,
        work_order=invoice.work_order,
        customer=invoice.customer,
        total=invoice.total,
        status=status,
        checks=checks,
        technician_notes=work_order.technician_notes,
        contract_notes=contract.notes if contract else "",
    )


def review_all(
    invoices: Sequence[DraftInvoice],
    work_orders: Sequence[WorkOrder],
    contracts: Sequence[Contract],
) -> list[DraftReview]:
    jobs = {job.work_order: job for job in work_orders}
    by_customer = {contract.customer: contract for contract in contracts}
    reviews = []
    for invoice in invoices:
        job = jobs[invoice.work_order]  # the database guarantees it exists
        reviews.append(review(invoice, job, by_customer.get(job.customer), invoices))
    return reviews
