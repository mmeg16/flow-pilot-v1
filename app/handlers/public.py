from __future__ import annotations

import asyncio
from difflib import get_close_matches

from telegram import CallbackQuery, Message, Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from app.copy import (
    BOOKING_DATE_PROMPT,
    BOOKING_NOTES_PROMPT,
    BOOKING_PHONE_PROMPT,
    BOOKING_SERVICE_PROMPT,
    BOOKING_TIME_PROMPT,
    CANCEL_MESSAGE,
    HANDOFF_REASON_PROMPT,
    MAIN_MENU_PROMPT,
    REQUEST_CATEGORY_VALIDATION_MESSAGE,
    REQUEST_DESCRIPTION_PROMPT,
    REQUEST_LOCATION_PROMPT,
    REQUEST_NOTES_PROMPT,
    REQUEST_URGENCY_PROMPT,
    STATUS_NOT_FOUND_MESSAGE,
    ask_question_intro,
    booking_intro,
    fallback_support,
    faq_responses,
    handoff_contact_prompt,
    handoff_intro,
    request_contact_prompt,
    request_intro,
    smart_request_intro,
    status_intro,
    welcome_message,
)
from app.formatters import admin_alert, booking_summary, handoff_summary, ops_sync_status_label, request_summary, status_summary
from app.intents import detect_faq_topic, looks_like_service_visit_request
from app.keyboards import (
    booking_services_keyboard,
    cancel_keyboard,
    contact_request_keyboard,
    faq_keyboard,
    main_menu_keyboard,
    request_categories_keyboard,
    urgency_keyboard,
)
from app.states import (
    BOOK_DATE,
    BOOK_NAME,
    BOOK_NOTES,
    BOOK_PHONE,
    BOOK_SERVICE,
    BOOK_TIME,
    HANDOFF_CONTACT,
    HANDOFF_NAME,
    HANDOFF_REASON,
    REQUEST_CATEGORY,
    REQUEST_CONTACT,
    REQUEST_DESCRIPTION,
    REQUEST_LOCATION,
    REQUEST_NOTES,
    REQUEST_URGENCY,
    STATUS_REFERENCE,
    END,
)
from app.utils import clean_text, escape, format_datetime, is_cancel, normalize_reference


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    profile = context.application.bot_data["profile"]
    await update.effective_message.reply_html(
        welcome_message(profile),
        reply_markup=main_menu_keyboard(),
    )


async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(MAIN_MENU_PROMPT, reply_markup=main_menu_keyboard())


async def ask_question(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    profile = context.application.bot_data["profile"]
    await update.effective_message.reply_html(ask_question_intro(), reply_markup=faq_keyboard(profile))


async def faq_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query: CallbackQuery = update.callback_query
    await query.answer()
    _, topic = query.data.split(":", 1)
    profile = context.application.bot_data["profile"]
    responses = faq_responses(profile)
    await query.message.reply_html(responses[topic], reply_markup=main_menu_keyboard())


async def start_booking(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["booking"] = {}
    profile = context.application.bot_data["profile"]
    await update.effective_message.reply_html(booking_intro(profile), reply_markup=cancel_keyboard())
    return BOOK_NAME


async def booking_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.effective_message.text
    if is_cancel(text):
        return await cancel_flow(update, context)
    context.user_data["booking"]["full_name"] = clean_text(text)
    await update.effective_message.reply_text(
        BOOKING_PHONE_PROMPT,
        reply_markup=contact_request_keyboard(),
    )
    return BOOK_PHONE


async def booking_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    message: Message = update.effective_message
    contact = message.contact.phone_number if message.contact else message.text
    if is_cancel(contact):
        return await cancel_flow(update, context)
    context.user_data["booking"]["phone_number"] = clean_text(contact)
    profile = context.application.bot_data["profile"]
    await message.reply_text(BOOKING_SERVICE_PROMPT, reply_markup=booking_services_keyboard(profile))
    return BOOK_SERVICE


async def booking_service(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.effective_message.text
    if is_cancel(text):
        return await cancel_flow(update, context)
    context.user_data["booking"]["service_type"] = clean_text(text)
    await update.effective_message.reply_text(BOOKING_DATE_PROMPT, reply_markup=cancel_keyboard())
    return BOOK_DATE


async def booking_date(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.effective_message.text
    if is_cancel(text):
        return await cancel_flow(update, context)
    context.user_data["booking"]["preferred_date"] = clean_text(text)
    await update.effective_message.reply_text(BOOKING_TIME_PROMPT, reply_markup=cancel_keyboard())
    return BOOK_TIME


async def booking_time(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.effective_message.text
    if is_cancel(text):
        return await cancel_flow(update, context)
    context.user_data["booking"]["preferred_time"] = clean_text(text)
    await update.effective_message.reply_text(
        BOOKING_NOTES_PROMPT,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=cancel_keyboard(),
    )
    return BOOK_NOTES


async def booking_notes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.effective_message.text
    if is_cancel(text):
        return await cancel_flow(update, context)
    notes = clean_text(text)
    booking = context.user_data["booking"]
    booking["notes"] = "" if notes.lower() == "none" else notes
    booking["chat_id"] = update.effective_chat.id
    booking["user_id"] = update.effective_user.id if update.effective_user else None
    db = context.application.bot_data["db"]
    reference_id = db.create_booking(booking)
    synced = await sync_reference(context, reference_id)
    await update.effective_message.reply_html(
        booking_summary(reference_id, booking),
        reply_markup=main_menu_keyboard(),
    )
    settings = context.application.bot_data["settings"]
    await notify_admins(
        context,
        admin_alert(
            "New Booking Request",
            reference_id,
            [
                f"<b>Client</b>: {escape(booking['full_name'])}",
                f"<b>Service</b>: {escape(booking['service_type'])}",
                f"<b>Preferred Date</b>: {escape(booking['preferred_date'])}",
                f"<b>Preferred Time</b>: {escape(booking['preferred_time'])}",
                f"<b>Contact</b>: {escape(booking['phone_number'])}",
                f"<b>Status</b>: Received",
                f"<b>Submitted</b>: {escape(format_datetime(update.effective_message.date))}",
                f"<b>Ops Sync</b>: {escape(ops_sync_status_label(settings.sheets_enabled, synced))}",
            ],
            f"Review the request and confirm availability. Dashboard: {settings.dashboard_base_url}",
        ),
    )
    context.user_data.pop("booking", None)
    return END


async def start_request(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["request"] = {}
    profile = context.application.bot_data["profile"]
    await update.effective_message.reply_html(request_intro(profile), reply_markup=request_categories_keyboard(profile))
    return REQUEST_CATEGORY


async def start_smart_request(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["request"] = {}
    profile = context.application.bot_data["profile"]
    await update.effective_message.reply_html(smart_request_intro(), reply_markup=request_categories_keyboard(profile))
    return REQUEST_CATEGORY


async def request_category(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.effective_message.text
    if is_cancel(text):
        return await cancel_flow(update, context)
    profile = context.application.bot_data["profile"]
    category = resolve_request_category(clean_text(text), profile.request_categories)
    if not category:
        await update.effective_message.reply_text(
            REQUEST_CATEGORY_VALIDATION_MESSAGE,
            reply_markup=request_categories_keyboard(profile),
        )
        return REQUEST_CATEGORY
    context.user_data["request"]["category"] = category
    await update.effective_message.reply_text(REQUEST_DESCRIPTION_PROMPT, reply_markup=cancel_keyboard())
    return REQUEST_DESCRIPTION


async def request_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.effective_message.text
    if is_cancel(text):
        return await cancel_flow(update, context)
    context.user_data["request"]["description"] = clean_text(text)
    profile = context.application.bot_data["profile"]
    await update.effective_message.reply_text(REQUEST_URGENCY_PROMPT, reply_markup=urgency_keyboard(profile))
    return REQUEST_URGENCY


async def request_urgency(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.effective_message.text
    if is_cancel(text):
        return await cancel_flow(update, context)
    context.user_data["request"]["urgency"] = clean_text(text)
    await update.effective_message.reply_text(REQUEST_LOCATION_PROMPT, reply_markup=cancel_keyboard())
    return REQUEST_LOCATION


async def request_location(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.effective_message.text
    if is_cancel(text):
        return await cancel_flow(update, context)
    context.user_data["request"]["location"] = clean_text(text)
    profile = context.application.bot_data["profile"]
    await update.effective_message.reply_text(request_contact_prompt(profile), reply_markup=contact_request_keyboard())
    return REQUEST_CONTACT


async def request_contact(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    message: Message = update.effective_message
    contact = message.contact.phone_number if message.contact else message.text
    if is_cancel(contact):
        return await cancel_flow(update, context)
    context.user_data["request"]["contact_details"] = clean_text(contact)
    await message.reply_text(
        REQUEST_NOTES_PROMPT,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=cancel_keyboard(),
    )
    return REQUEST_NOTES


async def request_notes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.effective_message.text
    if is_cancel(text):
        return await cancel_flow(update, context)
    notes = clean_text(text)
    request_data = context.user_data["request"]
    request_data["notes"] = "" if notes.lower() == "none" else notes
    request_data["chat_id"] = update.effective_chat.id
    request_data["user_id"] = update.effective_user.id if update.effective_user else None
    request_data["customer_name"] = update.effective_user.full_name if update.effective_user else "Telegram User"
    db = context.application.bot_data["db"]
    reference_id = db.create_service_request(request_data)
    synced = await sync_reference(context, reference_id)
    await update.effective_message.reply_html(
        request_summary(reference_id, request_data),
        reply_markup=main_menu_keyboard(),
    )
    settings = context.application.bot_data["settings"]
    await notify_admins(
        context,
        admin_alert(
            "New Service Request",
            reference_id,
            [
                f"<b>Client</b>: {escape(update.effective_user.full_name if update.effective_user else 'Telegram User')}",
                f"<b>Category</b>: {escape(request_data['category'])}",
                f"<b>Urgency</b>: {escape(request_data['urgency'])}",
                f"<b>Location</b>: {escape(request_data['location'])}",
                f"<b>Contact</b>: {escape(request_data['contact_details'])}",
                f"<b>Status</b>: Received",
                f"<b>Submitted</b>: {escape(format_datetime(update.effective_message.date))}",
                f"<b>Summary</b>: {escape(request_data['description'])}",
                f"<b>Ops Sync</b>: {escape(ops_sync_status_label(settings.sheets_enabled, synced))}",
            ],
            f"Review the request and assign the next action. Dashboard: {settings.dashboard_base_url}",
        ),
    )
    context.user_data.pop("request", None)
    return END


async def start_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.effective_message.reply_html(status_intro(), reply_markup=cancel_keyboard())
    return STATUS_REFERENCE


async def status_reference(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.effective_message.text
    if is_cancel(text):
        return await cancel_flow(update, context)
    reference_id = normalize_reference(text)
    db = context.application.bot_data["db"]
    row = db.find_status(reference_id)
    if not row:
        await update.effective_message.reply_html(
            STATUS_NOT_FOUND_MESSAGE,
            reply_markup=main_menu_keyboard(),
        )
        return END

    await update.effective_message.reply_html(
        status_summary(row["reference_id"], row["kind"], row["status"], row["created_at"]),
        reply_markup=main_menu_keyboard(),
    )
    return END


async def start_handoff(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["handoff"] = {}
    await update.effective_message.reply_html(handoff_intro(), reply_markup=cancel_keyboard())
    return HANDOFF_NAME


async def handoff_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.effective_message.text
    if is_cancel(text):
        return await cancel_flow(update, context)
    context.user_data["handoff"]["full_name"] = clean_text(text)
    profile = context.application.bot_data["profile"]
    await update.effective_message.reply_text(
        handoff_contact_prompt(profile),
        reply_markup=contact_request_keyboard(),
    )
    return HANDOFF_CONTACT


async def handoff_contact(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    message: Message = update.effective_message
    contact = message.contact.phone_number if message.contact else message.text
    if is_cancel(contact):
        return await cancel_flow(update, context)
    context.user_data["handoff"]["contact_details"] = clean_text(contact)
    await message.reply_text(
        HANDOFF_REASON_PROMPT,
        reply_markup=cancel_keyboard(),
    )
    return HANDOFF_REASON


async def handoff_reason(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.effective_message.text
    if is_cancel(text):
        return await cancel_flow(update, context)
    handoff = context.user_data["handoff"]
    handoff["reason"] = clean_text(text)
    handoff["chat_id"] = update.effective_chat.id
    handoff["user_id"] = update.effective_user.id if update.effective_user else None
    db = context.application.bot_data["db"]
    reference_id = db.create_handoff(handoff)
    synced = await sync_reference(context, reference_id)
    await update.effective_message.reply_html(
        handoff_summary(reference_id, handoff),
        reply_markup=main_menu_keyboard(),
    )
    settings = context.application.bot_data["settings"]
    await notify_admins(
        context,
        admin_alert(
            "New Human Follow-Up Request",
            reference_id,
            [
                f"<b>Client</b>: {escape(handoff['full_name'])}",
                f"<b>Contact</b>: {escape(handoff['contact_details'])}",
                f"<b>Status</b>: Open",
                f"<b>Submitted</b>: {escape(format_datetime(update.effective_message.date))}",
                f"<b>Reason</b>: {escape(handoff['reason'])}",
                f"<b>Ops Sync</b>: {escape(ops_sync_status_label(settings.sheets_enabled, synced))}",
            ],
            f"Follow up directly with the client. Dashboard: {settings.dashboard_base_url}",
        ),
    )
    context.user_data.pop("handoff", None)
    return END


async def cancel_flow(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    for key in ("booking", "request", "handoff"):
        context.user_data.pop(key, None)
    await update.effective_message.reply_text(
        CANCEL_MESSAGE,
        reply_markup=main_menu_keyboard(),
    )
    return END


async def natural_language_router(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int | None:
    text = clean_text(update.effective_message.text)
    profile = context.application.bot_data["profile"]
    topic = detect_faq_topic(text)
    if topic:
        await update.effective_message.reply_html(faq_responses(profile)[topic], reply_markup=main_menu_keyboard())
        return None

    if looks_like_service_visit_request(text):
        return await start_smart_request(update, context)

    await update.effective_message.reply_html(fallback_support(profile), reply_markup=main_menu_keyboard())
    return None


async def notify_admins(context: ContextTypes.DEFAULT_TYPE, message: str) -> None:
    settings = context.application.bot_data["settings"]
    if not settings.admin_chat_ids:
        return
    for chat_id in settings.admin_chat_ids:
        await context.bot.send_message(chat_id=chat_id, text=message, parse_mode=ParseMode.HTML)


async def sync_reference(context: ContextTypes.DEFAULT_TYPE, reference_id: str) -> bool:
    sheets_service = context.application.bot_data["sheets_service"]
    return await asyncio.to_thread(sheets_service.sync_reference, reference_id)


def resolve_request_category(value: str, categories: tuple[str, ...]) -> str | None:
    normalized_value = value.strip().lower()
    if not normalized_value:
        return None

    normalized_categories = {category.lower(): category for category in categories}
    if normalized_value in normalized_categories:
        return normalized_categories[normalized_value]

    for category in categories:
        lowered = category.lower()
        if normalized_value in lowered or lowered in normalized_value:
            return category

    keyword_mappings = (
        ("Technical Issue", ("internet", "network", "wifi", "technical", "tech", "system", "outage", "offline", "error", "issue", "problem")),
        ("Urgent Support", ("urgent", "asap", "emergency", "immediately", "critical")),
        ("Follow-Up Needed", ("follow up", "follow-up", "update", "check in", "callback")),
        ("New Service Request", ("new service", "proposal", "quote", "installation", "monthly support", "service request")),
        ("General Inquiry", ("question", "inquiry", "information", "details", "pricing")),
    )
    available_categories = set(categories)
    for category_name, keywords in keyword_mappings:
        if category_name in available_categories and any(keyword in normalized_value for keyword in keywords):
            return category_name

    matches = get_close_matches(normalized_value, list(normalized_categories.keys()), n=1, cutoff=0.6)
    if matches:
        return normalized_categories[matches[0]]

    return None
