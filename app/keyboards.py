from telegram import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

from app.config import BusinessProfile


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    rows = [
        ["Book a Service", "Make a Request"],
        ["Ask a Question", "Track Status"],
        ["Talk to Human"],
    ]
    return ReplyKeyboardMarkup(rows, resize_keyboard=True, one_time_keyboard=False)


def cancel_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup([["Cancel"]], resize_keyboard=True, one_time_keyboard=False)


def booking_services_keyboard(profile: BusinessProfile) -> ReplyKeyboardMarkup:
    rows = [[service] for service in profile.service_types]
    rows.append(["Cancel"])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True, one_time_keyboard=False)


def request_categories_keyboard(profile: BusinessProfile) -> ReplyKeyboardMarkup:
    rows = [[item] for item in profile.request_categories]
    rows.append(["Cancel"])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True, one_time_keyboard=False)


def urgency_keyboard(profile: BusinessProfile) -> ReplyKeyboardMarkup:
    rows = [[level] for level in profile.urgency_levels]
    rows.append(["Cancel"])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True, one_time_keyboard=False)


def contact_request_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [[KeyboardButton("Share Phone Number", request_contact=True)], ["Cancel"]],
        resize_keyboard=True,
        one_time_keyboard=False,
    )


def faq_keyboard(profile: BusinessProfile) -> InlineKeyboardMarkup:
    rows = []
    items = list(profile.faq_items)
    for index in range(0, len(items), 2):
        pair = items[index:index + 2]
        rows.append(
            [InlineKeyboardButton(item.label, callback_data=f"faq:{item.key}") for item in pair]
        )
    return InlineKeyboardMarkup(rows)
