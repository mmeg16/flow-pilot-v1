from __future__ import annotations

import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DEFAULT_DATABASE_PATH = "flow_pilot.db"
DEFAULT_BUSINESS_CONFIG_PATH = "app/business_profile.json"
DEFAULT_DASHBOARD_HOST = "127.0.0.1"
DEFAULT_DASHBOARD_PORT = 8000
DEFAULT_DASHBOARD_BASE_URL = f"http://{DEFAULT_DASHBOARD_HOST}:{DEFAULT_DASHBOARD_PORT}/dashboard"


@dataclass(frozen=True)
class FAQItem:
    key: str
    label: str
    title: str
    body: str


@dataclass(frozen=True)
class BusinessProfile:
    business_name: str
    tagline: str
    welcome_title: str
    welcome_subtitle: str
    booking_intro_title: str
    request_intro_title: str
    dashboard_title: str
    dashboard_subtitle: str
    support_contact_label: str
    admin_followup_label: str
    service_types: tuple[str, ...]
    request_categories: tuple[str, ...]
    urgency_levels: tuple[str, ...]
    statuses: tuple[str, ...]
    handoff_statuses: tuple[str, ...]
    faq_items: tuple[FAQItem, ...]


@dataclass(frozen=True)
class Settings:
    bot_token: str
    admin_chat_ids: tuple[int, ...]
    database_path: Path
    default_timezone: str
    business_config_path: Path
    sheets_enabled: bool
    google_sheets_spreadsheet_id: str
    google_sheets_oauth_client_file: Path | None
    google_sheets_oauth_token_file: Path | None
    google_sheets_worksheet_name: str
    dashboard_host: str
    dashboard_port: int
    dashboard_base_url: str


def _parse_admin_ids(raw: str) -> tuple[int, ...]:
    ids: list[int] = []
    for item in raw.split(","):
        item = item.strip()
        if item:
            ids.append(int(item))
    return tuple(ids)


def _resolve_path(raw_value: str, default_value: str) -> Path:
    value = raw_value.strip() or default_value
    value = value.strip().strip("\"'")
    value = os.path.expandvars(os.path.expanduser(value))
    path = Path(value)
    if not path.is_absolute():
        path = (BASE_DIR / path).resolve(strict=False)
    else:
        path = path.resolve(strict=False)
    return path


def _parse_bool(raw: str, default: bool = False) -> bool:
    value = raw.strip().lower()
    if not value:
        return default
    return value in {"1", "true", "yes", "on"}


def get_settings(require_bot_token: bool = True) -> Settings:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if require_bot_token and not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is required.")

    oauth_client_file = os.getenv("GOOGLE_SHEETS_OAUTH_CLIENT_FILE", "").strip()
    oauth_token_file = os.getenv("GOOGLE_SHEETS_OAUTH_TOKEN_FILE", "").strip()

    return Settings(
        bot_token=token,
        admin_chat_ids=_parse_admin_ids(os.getenv("ADMIN_CHAT_IDS", "")),
        database_path=_resolve_path(os.getenv("DATABASE_PATH", ""), DEFAULT_DATABASE_PATH),
        default_timezone=os.getenv("DEFAULT_TIMEZONE", "Africa/Cairo").strip() or "Africa/Cairo",
        business_config_path=_resolve_path(os.getenv("BUSINESS_CONFIG_PATH", ""), DEFAULT_BUSINESS_CONFIG_PATH),
        sheets_enabled=_parse_bool(os.getenv("GOOGLE_SHEETS_ENABLED", ""), default=True),
        google_sheets_spreadsheet_id=os.getenv("GOOGLE_SHEETS_SPREADSHEET_ID", "").strip(),
        google_sheets_oauth_client_file=_resolve_path(oauth_client_file, oauth_client_file) if oauth_client_file else None,
        google_sheets_oauth_token_file=_resolve_path(oauth_token_file, oauth_token_file) if oauth_token_file else None,
        google_sheets_worksheet_name=os.getenv("GOOGLE_SHEETS_WORKSHEET_NAME", "Operations").strip() or "Operations",
        dashboard_host=os.getenv("DASHBOARD_HOST", DEFAULT_DASHBOARD_HOST).strip() or DEFAULT_DASHBOARD_HOST,
        dashboard_port=int(os.getenv("DASHBOARD_PORT", str(DEFAULT_DASHBOARD_PORT)).strip() or str(DEFAULT_DASHBOARD_PORT)),
        dashboard_base_url=os.getenv("DASHBOARD_BASE_URL", DEFAULT_DASHBOARD_BASE_URL).strip()
        or DEFAULT_DASHBOARD_BASE_URL,
    )


@lru_cache(maxsize=4)
def load_business_profile(config_path: str, business_name_override: str = "") -> BusinessProfile:
    path = Path(config_path)
    raw = json.loads(path.read_text(encoding="utf-8"))

    faq_items = tuple(
        FAQItem(
            key=item["key"],
            label=item["label"],
            title=item["title"],
            body=item["body"],
        )
        for item in raw["faq_items"]
    )

    business_name = business_name_override.strip() or raw["business_name"]

    return BusinessProfile(
        business_name=business_name,
        tagline=raw["tagline"],
        welcome_title=raw["welcome_title"],
        welcome_subtitle=raw["welcome_subtitle"],
        booking_intro_title=raw["booking_intro_title"],
        request_intro_title=raw["request_intro_title"],
        dashboard_title=raw["dashboard_title"],
        dashboard_subtitle=raw["dashboard_subtitle"],
        support_contact_label=raw["support_contact_label"],
        admin_followup_label=raw["admin_followup_label"],
        service_types=tuple(raw["service_types"]),
        request_categories=tuple(raw["request_categories"]),
        urgency_levels=tuple(raw["urgency_levels"]),
        statuses=tuple(raw["statuses"]),
        handoff_statuses=tuple(raw["handoff_statuses"]),
        faq_items=faq_items,
    )


def get_business_profile(settings: Settings | None = None) -> BusinessProfile:
    settings = settings or get_settings()
    override = os.getenv("BUSINESS_NAME", "").strip()
    return load_business_profile(str(settings.business_config_path), override)
