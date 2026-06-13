"""Currency conversion via a third-party exchange-rate API.

Fetches "1 base -> X foreign" rates once per `base` and caches them in-process
for an hour so the summary endpoint never hammers the provider. Supports the
keyless `open.er-api.com` (default) and `?base=`-style providers such as
`exchangerate.host`.
"""
from __future__ import annotations

import threading
import time
from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

import requests
from django.conf import settings

_CACHE_TTL_SECONDS = 60 * 60
_cache: dict[str, tuple[float, dict]] = {}
_lock = threading.Lock()

TWO_PLACES = Decimal("0.01")


class RateUnavailable(Exception):
    """Raised when a usable exchange rate cannot be obtained."""


def _build_request(base: str) -> tuple[str, dict]:
    url = settings.EXCHANGE_RATE_API_URL.rstrip("/")
    if "open.er-api.com" in url:
        return f"{url}/{base}", {}
    if not url.endswith("/latest"):
        url = f"{url}/latest"
    params = {"base": base}
    if settings.EXCHANGE_RATE_API_KEY:
        params["access_key"] = settings.EXCHANGE_RATE_API_KEY
    return url, params


def _parse_as_of(data: dict) -> str:
    unix = data.get("time_last_update_unix")
    if unix:
        return datetime.fromtimestamp(unix, tz=timezone.utc).date().isoformat()
    if data.get("date"):
        return str(data["date"])
    return date.today().isoformat()


def get_rates(base: str | None = None) -> dict:
    """Return ``{"base", "rates", "as_of"}`` for ``base`` (default BASE_CURRENCY)."""
    base = (base or settings.BASE_CURRENCY).upper()
    now = time.time()

    cached = _cache.get(base)
    if cached and now - cached[0] < _CACHE_TTL_SECONDS:
        return cached[1]

    url, params = _build_request(base)
    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError) as exc:
        raise RateUnavailable(str(exc)) from exc

    rates = data.get("rates") or data.get("conversion_rates")
    if not rates:
        raise RateUnavailable("provider response contained no rates")

    payload = {
        "base": base,
        "rates": {k.upper(): Decimal(str(v)) for k, v in rates.items()},
        "as_of": _parse_as_of(data),
    }
    with _lock:
        _cache[base] = (now, payload)
    return payload


def convert(amount, from_currency: str, rates_payload: dict) -> tuple[Decimal, Decimal]:
    """Convert ``amount`` in ``from_currency`` into the payload's base currency.

    Returns ``(converted_amount, rate)`` where ``rate`` is base-units per 1 unit
    of ``from_currency`` (so ``converted = amount * rate``).
    """
    try:
        amount = Decimal(str(amount))
    except (InvalidOperation, TypeError) as exc:
        raise RateUnavailable(f"invalid amount: {amount!r}") from exc

    from_currency = (from_currency or rates_payload["base"]).upper()
    if from_currency == rates_payload["base"]:
        return amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP), Decimal("1")

    foreign_per_base = rates_payload["rates"].get(from_currency)
    if not foreign_per_base:
        raise RateUnavailable(f"no rate for {from_currency}")

    rate = Decimal("1") / foreign_per_base  # base per 1 unit of from_currency
    converted = (amount * rate).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    return converted, rate.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
