"""الدعم الفني: رسالة من العميل توصل للأدمن، ورد الأدمن يرجع لنفس العميل."""
from __future__ import annotations

import logging
from typing import Any

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.config import Config
from app.database.repo import Repo
from app.database.settings import Settings
from app.keyboards.admin import support_reply_kb
from app.keyboards.common import nav, retry_menu
from app.utils.i18n import Tr, esc
from app.utils.notify import notify_admins
from app.utils.states import Support
from app.utils.ui import reply, show, toast

logger = logging.getLogger(__name__)
router = Router(name="support")


@router.callback_query(F.data == "menu:support")
async def support_intro(call: CallbackQuery, state: FSMContext, settings: Settings, tr: Tr) -> None:
    intro = settings.content("support_intro", tr.lang)
    await state.set_state(Support.message)
    await show(call, f"{tr('support_title')}\n\n{intro}\n\n{tr('support_ask')}", nav(tr, back="menu:main"))
    await toast(call)


@router.message(Support.message)
async def support_message(
    message: Message, state: FSMContext, repo: Repo, tr: Tr, user: dict[str, Any], bot: Bot, cfg: Config
) -> None:
    body = (message.text or message.caption or "").strip()
    if not body:
        await reply(message, tr("unknown_input"), nav(tr, back="menu:main"))
        return
    if len(body) > 2000:
        body = body[:2000]

    await repo.support_add(user["tg_id"], "in", body)
    await state.clear()
    await reply(message, tr("support_sent"), retry_menu(tr, "menu:main"))

    username = f"@{user['username']}" if user.get("username") else "-"
    text = tr(
        "support_admin_new",
        name=esc(user.get("first_name") or "-"),
        username=esc(username),
        tg_id=user["tg_id"],
        text=esc(body),
    )
    await notify_admins(bot, cfg, text, support_reply_kb(tr, user["tg_id"]))
    logger.info("رسالة دعم من %s", user["tg_id"])
