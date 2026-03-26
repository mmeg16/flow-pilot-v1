from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class IntentResult:
    name: str
    confidence: float


INTENT_PATTERNS: dict[str, tuple[str, ...]] = {
    "booking": (
        "appointment",
        "book",
        "booking",
        "schedule",
        "tomorrow",
        "visit",
        "meeting",
    ),
    "request": (
        "request",
        "service",
        "problem",
        "issue",
        "need help",
        "support ticket",
    ),
    "question": (
        "working hours",
        "price",
        "pricing",
        "payment",
        "coverage",
        "cancel",
        "response time",
        "how much",
    ),
    "status": (
        "track",
        "status",
        "reference",
        "follow up",
        "update on",
    ),
    "handoff": (
        "human",
        "agent",
        "call me",
        "contact me",
        "someone contact",
        "representative",
    ),
}


FAQ_KEYWORDS: dict[str, tuple[str, ...]] = {
    "hours": ("hours", "working hours", "open", "available"),
    "pricing": ("pricing", "price", "cost", "quote", "how much"),
    "response_time": ("response time", "reply", "respond", "how fast"),
    "coverage": ("coverage", "area", "location", "zones"),
    "cancellation": ("cancel", "cancellation", "reschedule"),
    "payment": ("payment", "pay", "card", "cash", "invoice"),
}


def detect_intent(text: str) -> IntentResult:
    lowered = text.lower()
    scores: dict[str, float] = {}
    for intent, patterns in INTENT_PATTERNS.items():
        score = sum(1 for pattern in patterns if pattern in lowered)
        if score:
            scores[intent] = float(score)

    if not scores:
        return IntentResult(name="unknown", confidence=0.0)

    name, score = max(scores.items(), key=lambda item: item[1])
    return IntentResult(name=name, confidence=min(1.0, score / 3))


def detect_faq_topic(text: str) -> str | None:
    lowered = text.lower()
    best_match: tuple[str, int] | None = None
    for topic, patterns in FAQ_KEYWORDS.items():
        score = sum(1 for pattern in patterns if pattern in lowered)
        if score and (best_match is None or score > best_match[1]):
            best_match = (topic, score)
    return best_match[0] if best_match else None


def looks_like_service_visit_request(text: str) -> bool:
    lowered = text.lower()
    has_time_signal = any(token in lowered for token in ("tomorrow", "today", "around", "am", "pm"))
    has_issue_signal = any(token in lowered for token in ("issue", "problem", "office", "site", "someone"))
    return has_time_signal and has_issue_signal
