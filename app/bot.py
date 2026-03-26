from __future__ import annotations

import logging

from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    filters,
)

from app.config import get_settings
from app.config import get_business_profile
from app.db import Database
from app.handlers.admin import admin_counts, admin_handoffs, admin_recent, admin_update_status
from app.handlers.public import (
    ask_question,
    booking_date,
    booking_name,
    booking_notes,
    booking_phone,
    booking_service,
    booking_time,
    cancel_flow,
    faq_callback,
    handoff_contact,
    handoff_name,
    handoff_reason,
    main_menu,
    natural_language_router,
    request_category,
    request_contact,
    request_description,
    request_location,
    request_notes,
    request_urgency,
    start,
    start_booking,
    start_handoff,
    start_request,
    start_smart_request,
    start_status,
    status_reference,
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
)
from app.services import AnalyticsService, SheetsService


logging.basicConfig(
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)


def build_application() -> Application:
    settings = get_settings()
    profile = get_business_profile(settings)
    db = Database(settings.database_path)
    db.seed_demo_data()

    application = Application.builder().token(settings.bot_token).build()
    application.bot_data["settings"] = settings
    application.bot_data["profile"] = profile
    application.bot_data["db"] = db
    application.bot_data["analytics_service"] = AnalyticsService(db, profile)
    application.bot_data["sheets_service"] = SheetsService(settings, db)

    booking_conversation = ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^Book a Service$"), start_booking),
            MessageHandler(filters.Regex(r"(?i).*\b(appointment|book|booking|schedule|visit|meeting)\b.*"), start_booking),
        ],
        states={
            BOOK_NAME: [MessageHandler(filters.TEXT | filters.CONTACT, booking_name)],
            BOOK_PHONE: [MessageHandler(filters.TEXT | filters.CONTACT, booking_phone)],
            BOOK_SERVICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, booking_service)],
            BOOK_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, booking_date)],
            BOOK_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, booking_time)],
            BOOK_NOTES: [MessageHandler(filters.TEXT & ~filters.COMMAND, booking_notes)],
        },
        fallbacks=[MessageHandler(filters.Regex("^Cancel$"), cancel_flow)],
        allow_reentry=True,
    )

    request_conversation = ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^Make a Request$"), start_request),
            MessageHandler(
                filters.Regex(r"(?i).*\b(tomorrow|today|around|pm|am)\b.*\b(issue|problem|office|site|someone)\b.*"),
                start_smart_request,
            ),
            MessageHandler(filters.Regex(r"(?i).*\b(request|problem|issue|support ticket|need help)\b.*"), start_request),
        ],
        states={
            REQUEST_CATEGORY: [MessageHandler(filters.TEXT & ~filters.COMMAND, request_category)],
            REQUEST_DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, request_description)],
            REQUEST_URGENCY: [MessageHandler(filters.TEXT & ~filters.COMMAND, request_urgency)],
            REQUEST_LOCATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, request_location)],
            REQUEST_CONTACT: [MessageHandler(filters.TEXT | filters.CONTACT, request_contact)],
            REQUEST_NOTES: [MessageHandler(filters.TEXT & ~filters.COMMAND, request_notes)],
        },
        fallbacks=[MessageHandler(filters.Regex("^Cancel$"), cancel_flow)],
        allow_reentry=False,
    )

    status_conversation = ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^Track Status$"), start_status),
            MessageHandler(filters.Regex(r"(?i).*\b(track|status|reference|follow up|update on)\b.*"), start_status),
        ],
        states={STATUS_REFERENCE: [MessageHandler(filters.TEXT & ~filters.COMMAND, status_reference)]},
        fallbacks=[MessageHandler(filters.Regex("^Cancel$"), cancel_flow)],
        allow_reentry=True,
    )

    handoff_conversation = ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^Talk to Human$"), start_handoff),
            MessageHandler(filters.Regex(r"(?i).*\b(human|agent|contact me|call me|representative|someone contact)\b.*"), start_handoff),
        ],
        states={
            HANDOFF_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, handoff_name)],
            HANDOFF_CONTACT: [MessageHandler(filters.TEXT | filters.CONTACT, handoff_contact)],
            HANDOFF_REASON: [MessageHandler(filters.TEXT & ~filters.COMMAND, handoff_reason)],
        },
        fallbacks=[MessageHandler(filters.Regex("^Cancel$"), cancel_flow)],
        allow_reentry=True,
    )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("menu", main_menu))
    application.add_handler(CommandHandler("recent", admin_recent))
    application.add_handler(CommandHandler("counts", admin_counts))
    application.add_handler(CommandHandler("status_update", admin_update_status))
    application.add_handler(CommandHandler("handoffs", admin_handoffs))

    application.add_handler(booking_conversation)
    application.add_handler(request_conversation)
    application.add_handler(status_conversation)
    application.add_handler(handoff_conversation)

    application.add_handler(MessageHandler(filters.Regex("^Ask a Question$"), ask_question))
    application.add_handler(CallbackQueryHandler(faq_callback, pattern=r"^faq:"))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, natural_language_router))

    return application


def run() -> None:
    application = build_application()
    application.run_polling(drop_pending_updates=True, allowed_updates=None)
