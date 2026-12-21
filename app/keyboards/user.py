"""أزرار العميل: المنصات، طرق الدفع، المبالغ، الطلبات، الدعوة."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.keyboards.common import back_only, btn, with_nav
from app.utils.i18n import Tr
from app.utils.money import fmt_money

STATUS_KEYS = {
    "awaiting_payment": "st_pending",
    "pending": "st_pending",
    "done": "st_done",
    "rejected": "st_rejected",
    "expired": "st_expired",
}

STATUS_EMOJI = {
    "awaiting_payment": "⏳",
    "pending": "🕓",
    "done": "✅",
    "rejected": "❌",
    "expired": "⌛",
}


def platform_name(platform: dict[str, Any], lang: str) -> str:
    if lang == "en":
        return platform.get("name_en") or platform.get("name_ar") or ""
    return platform.get("name_ar") or platform.get("name_en") or ""


def method_name(method: dict[str, Any], lang: str) -> str:
    if lang == "en":
        return method.get("name_en") or method.get("name_ar") or ""
    return method.get("name_ar") or method.get("name_en") or ""


def platforms_kb(tr: Tr, platforms: list[dict[str, Any]], prefix: str, back: str = "menu:main") -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    pair: list[InlineKeyboardButton] = []
    for platform in platforms:
        label = f"{platform.get('emoji') or '🔹'} {platform_name(platform, tr.lang)}"
        pair.append(btn(label, f"{prefix}:{platform['id']}"))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)
    return with_nav(rows, tr, back=back)


def methods_kb(tr: Tr, methods: list[dict[str, Any]], prefix: str, back: str = "menu:topup") -> InlineKeyboardMarkup:
    rows = [[btn(method_name(method, tr.lang), f"{prefix}:{method['code']}")] for method in methods]
    return with_nav(rows, tr, back=back)


def amounts_kb(tr: Tr, presets: list[Decimal], prefix: str, back: str = "menu:main") -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    pair: list[InlineKeyboardButton] = []
    for preset in presets:
        pair.append(btn(fmt_money(preset, tr.lang), f"{prefix}:{preset}"))
        if len(pair) == 3:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)
    return with_nav(rows, tr, back=back)


def orders_kb(tr: Tr, requests: list[dict[str, Any]], back: str = "menu:main") -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for request in requests:
        status_key = STATUS_KEYS.get(request["status"], "st_pending")
        emoji = STATUS_EMOJI.get(request["status"], "•")
        kind_key = "kind_topup" if request["kind"] == "topup" else "kind_withdraw"
        label = (
            f"{emoji} {tr(kind_key)} • {fmt_money(request['amount'], tr.lang)} • "
            f"{tr(status_key)} • {request['ref']}"
        )
        rows.append([btn(label[:60], f"ord:{request['id']}")])
    return with_nav(rows, tr, back=back)


def share_kb(tr: Tr, link: str) -> InlineKeyboardMarkup:
    share_url = f"https://t.me/share/url?url={link}&text=" + "%D8%A7%D8%B9%D9%85%D9%84%20%D8%B4%D8%AD%D9%86%20%D8%B1%D8%B5%D9%8A%D8%AF%20%D9%85%D9%86%20FastPay"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=tr("ref_share"), url=share_url)],
            [btn(tr("btn_main_menu"), "menu:main")],
        ]
    )


def support_kb(tr: Tr, support_contact: str) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    handle = support_contact.lstrip("@")
    if handle:
        rows.append([InlineKeyboardButton(text=tr("btn_support"), url=f"https://t.me/{handle}")])
    rows.append([btn(tr("btn_back"), "menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def order_detail_kb(tr: Tr) -> InlineKeyboardMarkup:
    return back_only(tr, back="menu:orders")
