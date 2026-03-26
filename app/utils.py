from __future__ import annotations

import html
import re
from datetime import datetime


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def escape(value: str) -> str:
    return html.escape(value, quote=False)


def normalize_reference(value: str) -> str:
    return clean_text(value).upper()


def is_cancel(text: str | None) -> bool:
    return (text or "").strip().lower() == "cancel"


def current_year() -> int:
    return datetime.now().year


def format_timestamp(value: str) -> str:
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return value
    return parsed.strftime("%d %b %Y | %I:%M %p")


def format_datetime(value: datetime) -> str:
    return value.strftime("%d %b %Y | %I:%M %p")
