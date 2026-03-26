from __future__ import annotations

import asyncio

from telegram import Update
from telegram.ext import ContextTypes

from app.copy import (
    ADMIN_ONLY_MESSAGE,
    INVALID_STATUS_MESSAGE,
    NO_HANDOFFS_MESSAGE,
    NO_SUBMISSIONS_MESSAGE,
    REFERENCE_NOT_FOUND_ADMIN,
    status_updated_message,
)
from app.formatters import ops_sync_status_label
from app.utils import escape, format_timestamp, normalize_reference


def is_admin(context: ContextTypes.DEFAULT_TYPE, chat_id: int | None) -> bool:
    if chat_id is None:
        return False
    settings = context.application.bot_data["settings"]
    return chat_id in settings.admin_chat_ids


async def admin_guard(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    if is_admin(context, update.effective_chat.id if update.effective_chat else None):
        return True
    await update.effective_message.reply_text(ADMIN_ONLY_MESSAGE)
    return False


async def admin_recent(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await admin_guard(update, context):
        return
    db = context.application.bot_data["db"]
    rows = db.recent_submissions(limit=10)
    if not rows:
        await update.effective_message.reply_text(NO_SUBMISSIONS_MESSAGE)
        return
    lines = ["<b>Recent Operations Activity</b>", ""]
    for row in rows:
        lines.append(
            f"<code>{escape(row['reference_id'])}</code> | {escape(row['type'])} | {escape(row['status'])} | {escape(format_timestamp(row['created_at']))}"
        )
    await update.effective_message.reply_html("\n".join(lines))


async def admin_counts(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await admin_guard(update, context):
        return
    db = context.application.bot_data["db"]
    counts = db.counts()
    await update.effective_message.reply_html(
        "<b>Operations Snapshot</b>\n\n"
        f"<b>Bookings</b>: {counts['bookings']}\n"
        f"<b>Service Requests</b>: {counts['requests']}\n"
        f"<b>Human Follow-Ups</b>: {counts['handoffs']}\n"
        f"<b>Open Items</b>: {counts['open_items']}\n"
        f"<b>Completed Items</b>: {counts['completed_items']}"
    )


async def admin_update_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await admin_guard(update, context):
        return
    if len(context.args) < 2:
        profile = context.application.bot_data["profile"]
        allowed = ", ".join(profile.statuses + profile.handoff_statuses)
        await update.effective_message.reply_html(
            "Usage: <code>/status_update REFERENCE_ID STATUS</code>\n"
            f"Allowed statuses: {escape(allowed)}"
        )
        return

    reference_id = normalize_reference(context.args[0])
    status = " ".join(context.args[1:]).strip()
    profile = context.application.bot_data["profile"]
    allowed_statuses = set(profile.statuses) | set(profile.handoff_statuses)
    if status not in allowed_statuses:
        await update.effective_message.reply_html(
            f"{INVALID_STATUS_MESSAGE}\n\nAllowed values: {escape(', '.join(sorted(allowed_statuses)))}"
        )
        return
    db = context.application.bot_data["db"]
    updated = db.update_status(reference_id, status)
    if not updated:
        await update.effective_message.reply_text(REFERENCE_NOT_FOUND_ADMIN)
        return
    synced = await asyncio.to_thread(context.application.bot_data["sheets_service"].sync_reference, reference_id)
    settings = context.application.bot_data["settings"]
    await update.effective_message.reply_html(
        status_updated_message(escape(reference_id), escape(status))
        + "\n"
        + f"<b>Ops Sync</b>: {escape(ops_sync_status_label(settings.sheets_enabled, synced))}"
    )


async def admin_handoffs(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await admin_guard(update, context):
        return
    db = context.application.bot_data["db"]
    rows = [row for row in db.recent_submissions(limit=15) if row["type"] == "Human Handoff"]
    if not rows:
        await update.effective_message.reply_text(NO_HANDOFFS_MESSAGE)
        return
    lines = ["<b>Human Follow-Up Queue</b>", ""]
    for row in rows:
        lines.append(
            f"<code>{escape(row['reference_id'])}</code> | {escape(row['status'])} | {escape(format_timestamp(row['created_at']))}"
        )
    await update.effective_message.reply_html("\n".join(lines))
