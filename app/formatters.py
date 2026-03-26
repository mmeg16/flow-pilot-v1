from __future__ import annotations

from app.utils import escape, format_timestamp


def _card(title: str, lines: list[str], next_step: str) -> str:
    body = "\n".join(lines)
    return (
        f"<b>{escape(title)}</b>\n\n"
        f"{body}\n\n"
        f"<b>Next Step</b>: {escape(next_step)}"
    )


def booking_summary(reference_id: str, data: dict[str, str]) -> str:
    notes = data.get("notes") or "No additional notes provided."
    return _card(
        "Booking Logged Successfully",
        [
            f"<b>Reference</b>: <code>{escape(reference_id)}</code>",
            f"<b>Service</b>: {escape(data['service_type'])}",
            f"<b>Client</b>: {escape(data['full_name'])}",
            f"<b>Preferred Date</b>: {escape(data['preferred_date'])}",
            f"<b>Preferred Time</b>: {escape(data['preferred_time'])}",
            f"<b>Contact</b>: {escape(data['phone_number'])}",
            f"<b>Status</b>: Received",
            f"<b>Notes</b>: {escape(notes)}",
        ],
        "The operations team will review availability and confirm the booking shortly.",
    )


def request_summary(reference_id: str, data: dict[str, str]) -> str:
    notes = data.get("notes") or "No additional notes provided."
    return _card(
        "Service Request Logged",
        [
            f"<b>Reference</b>: <code>{escape(reference_id)}</code>",
            f"<b>Category</b>: {escape(data['category'])}",
            f"<b>Urgency</b>: {escape(data['urgency'])}",
            f"<b>Location</b>: {escape(data['location'])}",
            f"<b>Contact</b>: {escape(data['contact_details'])}",
            f"<b>Status</b>: Received",
            f"<b>Description</b>: {escape(data['description'])}",
            f"<b>Notes</b>: {escape(notes)}",
        ],
        "Your request has been routed for review and next-step assignment.",
    )


def handoff_summary(reference_id: str, data: dict[str, str]) -> str:
    return _card(
        "Human Follow-Up Logged",
        [
            f"<b>Reference</b>: <code>{escape(reference_id)}</code>",
            f"<b>Client</b>: {escape(data['full_name'])}",
            f"<b>Contact</b>: {escape(data['contact_details'])}",
            f"<b>Status</b>: Open",
            f"<b>Reason</b>: {escape(data['reason'])}",
        ],
        "A team member will review this request and contact you shortly.",
    )


def status_summary(reference_id: str, kind: str, status: str, created_at: str) -> str:
    return _card(
        "Reference Status",
        [
            f"<b>Reference</b>: <code>{escape(reference_id)}</code>",
            f"<b>Type</b>: {escape(kind)}",
            f"<b>Current Status</b>: {escape(status)}",
            f"<b>Logged</b>: {escape(format_timestamp(created_at))}",
        ],
        "If you need more help, you can submit a follow-up request or ask for a human specialist.",
    )


def admin_alert(title: str, reference_id: str, lines: list[str], action_line: str) -> str:
    body = "\n".join(lines)
    return (
        f"<b>{escape(title)}</b>\n\n"
        f"<b>Reference</b>: <code>{escape(reference_id)}</code>\n"
        f"{body}\n\n"
        f"<b>Recommended Action</b>: {escape(action_line)}"
    )


def ops_sync_status_label(sync_attempted: bool, synced: bool) -> str:
    if not sync_attempted:
        return "Local database only"
    if synced:
        return "Local database + Google Sheets"
    return "Saved locally, Sheets sync pending"
