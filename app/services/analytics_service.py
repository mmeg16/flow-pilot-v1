from __future__ import annotations

from collections import defaultdict

from app.config import BusinessProfile
from app.db import Database
from app.utils import format_timestamp


class AnalyticsService:
    def __init__(self, db: Database, profile: BusinessProfile) -> None:
        self.db = db
        self.profile = profile

    def dashboard_payload(self) -> dict[str, object]:
        counts = self.db.counts()
        recent_rows = self.db.recent_operational_records(limit=8)

        return {
            "kpis": [
                {"label": "Total Bookings", "value": counts["bookings"]},
                {"label": "Service Requests", "value": counts["requests"]},
                {"label": "Human Handoffs", "value": counts["handoffs"]},
                {"label": "Open Operations", "value": counts["open_items"]},
                {"label": "Completed Items", "value": counts["completed_items"]},
            ],
            "status_distribution": self._chart_rows(self.db.status_distribution()),
            "category_distribution": self._normalized_category_chart_rows(self.db.category_distribution()),
            "urgency_distribution": self._chart_rows(self.db.urgency_distribution()),
            "daily_submissions": self._chart_rows(self.db.daily_submissions()),
            "recent_submissions": [
                {
                    "created_at": format_timestamp(row["created_at"]),
                    "type": row["type"],
                    "reference_id": row["reference_id"],
                    "customer_name": row["customer_name"] or "Telegram User",
                    "category_service": row["category_service"],
                    "status": row["status"],
                    "urgency": row["urgency"] or "-",
                }
                for row in recent_rows
            ],
        }

    @staticmethod
    def _chart_rows(rows: list[object]) -> dict[str, list[object]]:
        labels: list[str] = []
        values: list[int] = []
        for row in rows:
            labels.append(row["label"])
            values.append(int(row["total"]))
        return {"labels": labels, "values": values}

    def _normalized_category_chart_rows(self, rows: list[object]) -> dict[str, list[object]]:
        totals: dict[str, int] = defaultdict(int)
        ordered_labels = [*self.profile.service_types, *self.profile.request_categories, "Human Follow-Up", "Other Intake"]

        for row in rows:
            label = self._normalize_category_label(str(row["label"]))
            totals[label] += int(row["total"])

        labels = [label for label in ordered_labels if totals.get(label)]
        values = [totals[label] for label in labels]
        return {"labels": labels, "values": values}

    def _normalize_category_label(self, raw_label: str) -> str:
        value = raw_label.strip()
        if not value:
            return "Other Intake"

        exact_labels = {label.lower(): label for label in (*self.profile.service_types, *self.profile.request_categories, "Human Follow-Up")}
        lowered = value.lower()
        if lowered in exact_labels:
            return exact_labels[lowered]

        request_keywords = (
            ("Technical Issue", ("internet", "network", "wifi", "technical", "tech", "system", "outage", "offline", "error", "issue", "problem")),
            ("Urgent Support", ("urgent", "asap", "emergency", "immediately", "critical")),
            ("Follow-Up Needed", ("follow up", "follow-up", "update", "check in", "callback")),
            ("New Service Request", ("new service", "proposal", "quote", "installation", "monthly support", "service request")),
            ("General Inquiry", ("question", "inquiry", "information", "details", "pricing")),
        )
        available_requests = set(self.profile.request_categories)
        for label, keywords in request_keywords:
            if label in available_requests and any(keyword in lowered for keyword in keywords):
                return label

        for label in self.profile.service_types:
            if lowered in label.lower() or label.lower() in lowered:
                return label

        return "Other Intake"
