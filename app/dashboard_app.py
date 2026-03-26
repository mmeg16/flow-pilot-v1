from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import get_business_profile, get_settings
from app.db import Database
from app.services.analytics_service import AnalyticsService


settings = get_settings(require_bot_token=False)
profile = get_business_profile(settings)
db = Database(settings.database_path)
db.seed_demo_data()
analytics_service = AnalyticsService(db, profile)

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "dashboard" / "templates"))

app = FastAPI(title=f"{profile.business_name} Dashboard")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "dashboard" / "static")), name="static")


@app.get("/", include_in_schema=False)
async def root() -> RedirectResponse:
    return RedirectResponse(url="/dashboard")


@app.get("/dashboard")
async def dashboard(request: Request):
    payload = analytics_service.dashboard_payload()
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "profile": profile,
            "payload": payload,
            "status_chart": json.dumps(payload["status_distribution"]),
            "category_chart": json.dumps(payload["category_distribution"]),
            "urgency_chart": json.dumps(payload["urgency_distribution"]),
            "daily_chart": json.dumps(payload["daily_submissions"]),
        },
    )
