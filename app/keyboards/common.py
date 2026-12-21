"""أزرار مشتركة: القائمة الرئيسية، رجوع، إلغاء، تأكيد، إعادة المحاولة."""
from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.utils.i18n import Tr


def btn(text: str, data: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=data)


def main_menu(tr: Tr) -> InlineKeyboardMarkup:
    rows = [
        [btn(tr("btn_topup"), "menu:topup"), btn(tr("btn_withdraw"), "menu:withdraw")],
        [btn(tr("btn_orders"), "menu:orders"), btn(tr("btn_prices"), "menu:prices")],
        [btn(tr("btn_offers"), "menu:offers"), btn(tr("btn_referral"), "menu:referral")],
        [btn(tr("btn_support"), "menu:support"), btn(tr("btn_faq"), "menu:faq")],
        [btn(tr("btn_language"), "menu:lang")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def nav(tr: Tr, back: str | None = "menu:main", cancel: str | None = "flow:cancel") -> InlineKeyboardMarkup:
    """رجوع + إلغاء في كل خطوة."""
    row: list[InlineKeyboardButton] = []
    if back:
        row.append(btn(tr("btn_back"), back))
    if cancel:
        row.append(btn(tr("btn_cancel"), cancel))
    return InlineKeyboardMarkup(inline_keyboard=[row] if row else [])


def with_nav(rows: list[list[InlineKeyboardButton]], tr: Tr, back: str | None = "menu:main") -> InlineKeyboardMarkup:
    rows = [list(row) for row in rows]
    nav_row: list[InlineKeyboardButton] = []
    if back:
        nav_row.append(btn(tr("btn_back"), back))
    nav_row.append(btn(tr("btn_cancel"), "flow:cancel"))
    rows.append(nav_row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def confirm_edit(tr: Tr, ok_data: str, edit_data: str, cancel: str = "flow:cancel") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [btn(tr("btn_confirm"), ok_data)],
            [btn(tr("btn_edit"), edit_data), btn(tr("btn_cancel"), cancel)],
        ]
    )


def retry_menu(tr: Tr, retry_data: str = "menu:main", extra: str | None = None) -> InlineKeyboardMarkup:
    rows = [[btn(tr("btn_retry"), retry_data)]]
    if extra:
        rows.append([btn(tr("btn_main_menu"), extra)])
    else:
        rows.append([btn(tr("btn_main_menu"), "menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def back_only(tr: Tr, back: str = "menu:main") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[btn(tr("btn_back"), back)]])


def lang_kb(tr: Tr) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [btn(tr("lang_ar"), "lang:ar")],
            [btn(tr("lang_en"), "lang:en")],
            [btn(tr("btn_back"), "menu:main")],
        ]
    )
