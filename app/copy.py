from __future__ import annotations

from app.config import BusinessProfile


MAIN_MENU_PROMPT = "Choose an option below, or describe your request in one message."
BOOKING_NAME_PROMPT = "Please enter the client's full name."
BOOKING_PHONE_PROMPT = "What is the best phone number for confirmation?"
BOOKING_SERVICE_PROMPT = "Select the service type."
BOOKING_DATE_PROMPT = "What date would you prefer? You can write a date like 22 Mar 2026 or a phrase like tomorrow."
BOOKING_TIME_PROMPT = "What time would you prefer? Example: 5:00 PM."
BOOKING_NOTES_PROMPT = "Any additional notes for the team? If not, reply with `none`."
REQUEST_DESCRIPTION_PROMPT = "Please describe the issue or service need."
REQUEST_URGENCY_PROMPT = "How urgent is this request?"
REQUEST_LOCATION_PROMPT = "What is the service location or address?"
REQUEST_NOTES_PROMPT = "Any additional notes for the team? If not, reply with `none`."
REQUEST_CATEGORY_VALIDATION_MESSAGE = "Please choose one of the listed categories, or send a close match such as Technical Issue or New Service Request."
HANDOFF_REASON_PROMPT = "What would you like the team to help you with?"
STATUS_NOT_FOUND_MESSAGE = (
    "I could not find that reference. Please check the ID and try again, or choose another option below."
)
ADMIN_ONLY_MESSAGE = "This command is available only in authorized admin chats."
NO_SUBMISSIONS_MESSAGE = "No recent submissions are available yet."
NO_HANDOFFS_MESSAGE = "No open handoff items are available right now."
REFERENCE_NOT_FOUND_ADMIN = "No record was found for that reference."
INVALID_STATUS_MESSAGE = "That status is not valid for this demo."
CANCEL_MESSAGE = "The current flow has been cancelled. You can start again at any time from the menu."


def welcome_message(profile: BusinessProfile) -> str:
    return (
        f"<b>Welcome to {profile.business_name}</b>\n\n"
        f"<b>{profile.welcome_title}</b>\n"
        f"{profile.welcome_subtitle}\n\n"
        "I can help you:\n"
        "- schedule a service\n"
        "- log a new request\n"
        "- answer common questions\n"
        "- track an existing reference\n"
        "- connect you with a human specialist\n\n"
        "Choose an option below or send a message in plain language such as:\n"
        "<i>I need an appointment tomorrow</i>\n"
        "<i>Can someone contact me?</i>\n"
        "<i>What are your working hours?</i>"
    )


def ask_question_intro() -> str:
    return (
        "<b>Support and FAQs</b>\n\n"
        "Choose a topic below, or send your question in plain language."
    )


def booking_intro(profile: BusinessProfile) -> str:
    return (
        f"<b>{profile.booking_intro_title}</b>\n\n"
        "I will collect a few details and prepare a polished booking record for the operations team.\n\n"
        "What is your full name?"
    )


def request_intro(profile: BusinessProfile) -> str:
    return (
        f"<b>{profile.request_intro_title}</b>\n\n"
        "Share the details and I will route your request for the right type of follow-up.\n\n"
        "Which category best matches your request?"
    )


def smart_request_intro() -> str:
    return (
        "I can help with that. It sounds like you need a service visit or operational follow-up.\n\n"
        "Let me collect a few details so I can route this request correctly."
    )


def status_intro() -> str:
    return (
        "<b>Track Status</b>\n\n"
        "Send your reference ID to check the latest status.\n\n"
        "Examples:\n"
        "<code>BKG-2026-0007</code>\n"
        "<code>SRV-2026-0012</code>"
    )


def handoff_intro() -> str:
    return (
        "<b>Talk to Human</b>\n\n"
        "I can arrange a direct follow-up from a team member.\n\n"
        "What is your full name?"
    )


def request_contact_prompt(profile: BusinessProfile) -> str:
    return f"{profile.support_contact_label}."


def handoff_contact_prompt(profile: BusinessProfile) -> str:
    return f"What is the {profile.support_contact_label.lower()}?"


def status_updated_message(reference_id: str, status: str) -> str:
    return (
        "<b>Status Updated</b>\n\n"
        f"<b>Reference</b>: <code>{reference_id}</code>\n"
        f"<b>Current Status</b>: {status}"
    )


def faq_responses(profile: BusinessProfile) -> dict[str, str]:
    return {
        item.key: f"<b>{item.title}</b>\n\n{item.body}"
        for item in profile.faq_items
    }


def fallback_support(profile: BusinessProfile) -> str:
    return (
        f"I can help you with bookings, service requests, support questions, status tracking, or {profile.admin_followup_label.lower()}.\n\n"
        "Try one of these:\n"
        "- I need an appointment tomorrow\n"
        "- I want to request a service\n"
        "- What are your working hours?\n"
        "- Can someone contact me?"
    )
