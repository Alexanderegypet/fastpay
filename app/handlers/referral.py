"""ادعُ صديق واكسب: لينك دعوة شخصي + عدد الدعوات + إجمالي البونص."""
from __future__ import annotations

from typing import Any

from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery

from app.database.repo import Repo
from app.database.settings import Settings
from app.keyboards.common import back_only
from app.keyboards.user import share_kb
from app.utils.i18n import Tr
from app.utils.money import fmt_money
from app.utils.ui import show, toast

router = Router(name="referral")


async def invite_link(bot: Bot, tg_id: int) -> str:
    me = await bot.me()
    return f"https://t.me/{me.username}?start=ref_{tg_id}"


@router.callback_query(F.data == "menu:referral")
async def referral_page(
    call: CallbackQuery, repo: Repo, settings: Settings, tr: Tr, user: dict[str, Any], bot: Bot
) -> None:
    count, total = await repo.referral_stats(user["tg_id"])
    link = await invite_link(bot, user["tg_id"])
    bonus = fmt_money(settings.get_str("referral_bonus", "0"), tr.lang)
    text = f"{tr('ref_title')}\n\n" + tr("ref_body", link=link, count=count, total=fmt_money(total, tr.lang), bonus=bonus)
    await show(call, text, share_kb(tr, link))
    await toast(call)
