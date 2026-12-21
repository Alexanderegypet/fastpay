"""أدوات الأدمن: بحث، حظر/فك حظر، برودكاست، تصدير."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from app.config import Config
from app.database import stats as stats_mod
from app.database.core import Database
from app.database.repo import Repo
from app.database.settings import Settings
from app.keyboards.admin import admin_back, broadcast_confirm, broadcast_segments, export_menu
from app.keyboards.common import nav, retry_menu
from app.utils.clock import days_ago_iso, start_of_day_iso, start_of_month_iso
from app.utils.export import build_csv, build_xlsx
from app.utils.i18n import Tr, esc
from app.utils.notify import safe_send
from app.utils.render import status_label
from app.utils.states import AdminFlow
from app.utils.ui import reply, show, toast
from app.utils.validators import normalize_username

logger = logging.getLogger(__name__)
router = Router(name="admin_tools")


# -------------------------------------------------------------------- search
@router.callback_query(F.data == "adm:search")
async def search_start(call: CallbackQuery, state: FSMContext, tr: Tr) -> None:
    await state.set_state(AdminFlow.search)
    await show(call, tr("adm_search_ask"), nav(tr, back="adm:menu", cancel="adm:menu"))
    await toast(call)


@router.message(AdminFlow.search)
async def search_run(message: Message, state: FSMContext, db: Database, tr: Tr, cfg: Config) -> None:
    query = (message.text or "").strip()
    if not query:
        await reply(message, tr("adm_search_ask"), nav(tr, back="adm:menu", cancel="adm:menu"))
        return
    result = await stats_mod.search(db, query)
    await state.clear()

    if not result["requests"] and not result["users"]:
        await reply(message, tr("adm_search_none"), retry_menu(tr, "adm:menu"))
        return

    for user in result["users"][:3]:
        username = f"@{user['username']}" if user.get("username") else "-"
        await reply(
            message,
            tr(
                "adm_search_user",
                name=esc(user.get("first_name") or "-"),
                username=esc(username),
                tg_id=user["tg_id"],
                count="-",
                banned=("✅" if user.get("is_banned") else "❌"),
            ),
            admin_back(tr),
        )

    for request in result["requests"][:10]:
        text = (
            f"<code>{esc(request['ref'])}</code>\n"
            f"{esc(request.get('platform_name') or '-')} • <code>{esc(request['account'])}</code>\n"
            f"{request['amount']} • {status_label(tr, request['status'])}"
        )
        await reply(message, text, admin_back(tr))


# ----------------------------------------------------------------- ban/unban
@router.callback_query(F.data == "adm:ban")
async def ban_start(call: CallbackQuery, state: FSMContext, tr: Tr) -> None:
    await state.set_state(AdminFlow.ban_query)
    await show(call, tr("adm_ban_ask"), nav(tr, back="adm:menu", cancel="adm:menu"))
    await toast(call)


@router.message(AdminFlow.ban_query)
async def ban_toggle(message: Message, state: FSMContext, repo: Repo, tr: Tr, user: dict[str, Any]) -> None:
    query = (message.text or "").strip()
    target = None
    if query.isdigit():
        target = await repo.user_get(int(query))
    else:
        username = normalize_username(query)
        if username:
            target = await repo.user_by_username(username)

    if not target:
        await reply(message, tr("adm_user_not_found"), retry_menu(tr, "adm:menu"))
        return
    if await repo.is_admin(target["tg_id"]):
        await reply(message, tr("adm_no_access"), admin_back(tr))
        return

    new_state = not bool(target.get("is_banned"))
    await repo.user_set_ban(target["tg_id"], new_state)
    await repo.log_action(user["tg_id"], "ban" if new_state else "unban", str(target["tg_id"]))
    await state.clear()
    key = "adm_ban_done" if new_state else "adm_unban_done"
    await reply(message, tr(key, tg_id=target["tg_id"]), admin_back(tr))


# ---------------------------------------------------------------- broadcast
@router.callback_query(F.data == "adm:bcast")
async def broadcast_start(call: CallbackQuery, state: FSMContext, tr: Tr) -> None:
    await state.set_state(AdminFlow.broadcast_text)
    await show(call, tr("adm_broadcast_text"), nav(tr, back="adm:menu", cancel="adm:menu"))
    await toast(call)


@router.message(AdminFlow.broadcast_text)
async def broadcast_text(message: Message, state: FSMContext, tr: Tr) -> None:
    body = (message.text or "").strip()
    if not body:
        await reply(message, tr("adm_broadcast_text"), nav(tr, back="adm:menu", cancel="adm:menu"))
        return
    await state.update_data(broadcast_text=body[:3500])
    await state.set_state(AdminFlow.broadcast_confirm)
    await reply(message, tr("adm_broadcast_segment"), broadcast_segments(tr))


@router.callback_query(F.data.startswith("adm:bcast:"))
async def broadcast_segment(
    call: CallbackQuery, state: FSMContext, repo: Repo, tr: Tr, user: dict[str, Any], bot: Bot, cfg: Config
) -> None:
    segment = (call.data or "").split(":")[2]
    data = await state.get_data()
    body = data.get("broadcast_text")

    if segment == "go":
        if not body:
            await toast(call, tr("adm_broadcast_text"), alert=True)
            return
        await state.clear()
        ids = await repo.user_ids(data.get("segment", "all"))
        await show(call, tr("adm_broadcast_confirm", count=len(ids), text=esc(body)), None)
        sent = failed = 0
        for chat_id in ids:
            if await safe_send(bot, chat_id, body):
                sent += 1
            else:
                failed += 1
            await asyncio.sleep(0.05)
        await repo.log_action(user["tg_id"], "broadcast", data.get("segment", "all"), f"{sent}/{failed}")
        await call.message.answer(tr("adm_broadcast_done", sent=sent, failed=failed), reply_markup=admin_back(tr))
        await toast(call)
        return

    if segment not in {"all", "active", "pending", "topup"}:
        await toast(call)
        return
    ids = await repo.user_ids(segment)
    await state.update_data(segment=segment)
    await show(call, tr("adm_broadcast_confirm", count=len(ids), text=esc(body or "")), broadcast_confirm(tr))
    await toast(call)


# ------------------------------------------------------------------- export
@router.callback_query(F.data == "adm:export")
async def export_menu_page(call: CallbackQuery, tr: Tr) -> None:
    await show(call, tr("adm_export_title") + "\n\n" + tr("adm_export_ask"), export_menu(tr))
    await toast(call)


@router.callback_query(F.data.startswith("adm:exp:"))
async def export_run(call: CallbackQuery, repo: Repo, tr: Tr, user: dict[str, Any]) -> None:
    parts = (call.data or "").split(":")
    if len(parts) < 4:
        await toast(call)
        return
    period, fmt = parts[2], parts[3]
    since = {"today": start_of_day_iso(), "month": start_of_month_iso(), "all": None}.get(period, None)
    requests = await repo.requests_since(since_iso=since)
    if not requests:
        await show(call, tr("adm_export_empty"), admin_back(tr))
        await toast(call)
        return

    usernames: dict[int, str] = {}
    for request in requests:
        user_id = int(request["user_id"])
        if user_id in usernames:
            continue
        row = await repo.user_get(user_id)
        usernames[user_id] = (row or {}).get("username") or ""

    if fmt == "xlsx":
        payload = build_xlsx(requests, usernames)
        if payload is None:
            fmt = "csv"
    if fmt == "csv":
        payload = build_csv(requests, usernames)

    filename = f"fastpay-{period}-{len(requests)}.{fmt}"
    document = BufferedInputFile(payload, filename=filename)
    await call.message.answer_document(document, caption=f"📤 {len(requests)} طلب")
    await repo.log_action(user["tg_id"], "export", period, f"{len(requests)} {fmt}")
    await toast(call)
