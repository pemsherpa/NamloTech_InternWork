"""Chat-bot delivery for budget alerts (Telegram by default)."""
from __future__ import annotations

import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def send_telegram_message(text: str) -> bool:
    """Send ``text`` to the configured Telegram chat. Returns success boolean."""
    token = settings.BOT_TOKEN
    chat_id = settings.BOT_CHAT_ID
    if not token or not chat_id:
        logger.warning("BOT_TOKEN / BOT_CHAT_ID not configured; skipping alert.")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        resp = requests.post(
            url, json={"chat_id": chat_id, "text": text}, timeout=10
        )
        resp.raise_for_status()
        return True
    except requests.RequestException as exc:
        logger.error("Failed to deliver budget alert: %s", exc)
        return False
