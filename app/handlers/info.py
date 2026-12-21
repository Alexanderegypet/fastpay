"""الأسعار والحدود، العروض والبونص، الأسئلة الشائعة."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from app.database.settings import Settings
from app.keyboards.common import back_only
from app.utils.i18n import Tr
from app.utils.money import fmt_money, fmt_percent
from app.utils.ui import show, toast

router = Router(name="info")


@router.callback_query(F.data == "menu:prices")
async def prices(call: CallbackQuery, settings: Settings, tr: Tr) -> None:
    text = tr(
        "prices_body",
        min_topup=fmt_money(settings.get_str("min_topup", "50"), tr.lang),
        max_topup=fmt_money(settings.get_str("max_topup", "20000"), tr.lang),
        fee_topup=_fee_text(settings.get_str("fee_percent_topup", "0"), settings.get_str("fee_fixed_topup", "0"), tr),
        bonus_topup=fmt_percent(settings.get_str("bonus_percent_topup", "0")),
        min_withdraw=fmt_money(settings.get_str("min_withdraw", "100"), tr.lang),
        max_withdraw=fmt_money(settings.get_str("max_withdraw", "15000"), tr.lang),
        fee_withdraw=_fee_text(
            settings.get_str("fee_percent_withdraw", "2"), settings.get_str("fee_fixed_withdraw", "0"), tr
        ),
    )
    note = settings.content("prices_note", tr.lang)
    body = f"{tr('prices_title')}\n\n{text}"
    if note:
        body += f"\n\n{note}"
    await show(call, body, back_only(tr))
    await toast(call)


def _fee_text(percent: str, fixed: str, tr: Tr) -> str:
    parts = []
    if float(percent or 0) > 0:
        parts.append(fmt_percent(percent))
    if float(fixed or 0) > 0:
        parts.append(fmt_money(fixed, tr.lang))
    if not parts:
        return "مجانًا" if tr.lang == "ar" else "Free"
    return " + ".join(parts)


@router.callback_query(F.data == "menu:offers")
async def offers(call: CallbackQuery, settings: Settings, tr: Tr) -> None:
    body = settings.content("offers", tr.lang)
    bonus = settings.get_str("bonus_percent_topup", "0")
    referral = settings.get_str("referral_bonus", "0")
    text = f"{tr('offers_title')}\n\n{body}"
    if float(bonus or 0) > 0:
        text += "\n\n" + (
            f"🎁 بونص شحن دلوقتي: {fmt_percent(bonus)}"
            if tr.lang == "ar"
            else f"🎁 Current top-up bonus: {fmt_percent(bonus)}"
        )
    if float(referral or 0) > 0:
        text += "\n" + (
            f"🤝 مكافأة دعوة صاحب: {fmt_money(referral, tr.lang)} لكل طرف"
            if tr.lang == "ar"
            else f"🤝 Referral reward: {fmt_money(referral, tr.lang)} per side"
        )
    await show(call, text, back_only(tr))
    await toast(call)


@router.callback_query(F.data == "menu:faq")
async def faq(call: CallbackQuery, settings: Settings, tr: Tr) -> None:
    body = settings.content("faq", tr.lang)
    await show(call, f"{tr('faq_title')}\n\n{body}", back_only(tr))
    await toast(call)
