"""Budget threshold checks that fire a bot alert when a category goes over limit.

The public entry point :func:`schedule_budget_check` runs the whole check
(DB query + currency conversion + delivery) on a background thread so the alert
is sent off the request/response path.
"""
from __future__ import annotations

import logging
import threading
from decimal import Decimal

from django.conf import settings

from . import alerts, currency

logger = logging.getLogger(__name__)

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def _month_total_in_base(expenses, rates) -> Decimal:
    total = Decimal("0")
    for exp in expenses:
        try:
            converted, _ = currency.convert(exp.amount, exp.currency, rates)
        except currency.RateUnavailable:
            # Fall back to the raw amount rather than dropping it from the total.
            converted = Decimal(str(exp.amount))
        total += converted
    return total


def check_budget(expense_id: int) -> None:
    """Send an alert if ``expense_id`` pushed its category over the monthly limit."""
    from expenses.models import Expense  # local import to avoid app-loading issues

    try:
        expense = Expense.objects.select_related("category", "owner").get(pk=expense_id)
    except Expense.DoesNotExist:
        return

    category = expense.category
    if category.monthly_limit is None:
        return

    month_expenses = list(
        Expense.objects.filter(
            owner=expense.owner,
            category=category,
            date__year=expense.date.year,
            date__month=expense.date.month,
        )
    )

    try:
        rates = currency.get_rates()
    except currency.RateUnavailable as exc:
        logger.error("Budget check skipped, rates unavailable: %s", exc)
        return

    total_after = _month_total_in_base(month_expenses, rates)
    this_converted, _ = currency.convert(expense.amount, expense.currency, rates)
    total_before = total_after - this_converted
    limit = category.monthly_limit

    # Only alert on the expense that actually crosses the limit (no spamming).
    if total_before <= limit < total_after:
        month_label = f"{MONTHS[expense.date.month - 1]} {expense.date.year}"
        text = (
            f'\u26a0\ufe0f Budget alert: "{category.name}" is over its monthly limit.\n'
            f"Spent {total_after:.2f} / {limit:.2f} {settings.BASE_CURRENCY} "
            f"for {month_label}."
        )
        alerts.send_telegram_message(text)


def schedule_budget_check(expense_id: int) -> None:
    """Run :func:`check_budget` on a daemon thread (off the request path)."""
    threading.Thread(
        target=check_budget, args=(expense_id,), daemon=True
    ).start()
