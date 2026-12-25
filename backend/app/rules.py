"""Plain rules that decide what happens to each item. No LLM here."""

import re

from app.models import Invoice, ReplyDecision, ReplyItem

# "invoice 4", "Invoice no. 4", "invoices 4 and 5", "#4". References such as "invoice 4-17"
# are skipped, because reading them as invoice 4 would be a guess.
NUMBER = r"\d{1,9}(?![\w]|[-/.]\w)"
INVOICE_NUMBERS = re.compile(
    rf"(?:\binvoices?\s*(?:number|no\.?)?\s*#?|#)\s*({NUMBER}(?:\s*(?:,|&|and)\s*#?{NUMBER})*)",
    re.IGNORECASE,
)


def find_invoice_id(message: str) -> int | None:
    """The invoice the message names, or None if it names none or several."""
    ids = {
        int(number)
        for group in INVOICE_NUMBERS.findall(message)
        for number in re.findall(r"\d+", group)
    }
    return ids.pop() if len(ids) == 1 else None


def decide(item: ReplyItem, invoice: Invoice | None) -> ReplyDecision:
    if item.type != "already_paid":
        action, needs_person = "Review by a person", True
    elif invoice is not None and invoice.status == "paid":
        action, needs_person = "Pause reminders (payment found)", False
    else:
        action, needs_person = "Pause reminders, look for the payment", True
    return ReplyDecision(
        type=item.type, quote=item.quote, action=action, needs_person=needs_person
    )
