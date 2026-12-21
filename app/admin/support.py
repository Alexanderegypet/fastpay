"""رد الأدمن على رسائل الدعم."""
from __future__ import annotations

from typing import Any

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from app.database.repo import Repo
from app.database.settings import Settings
from app.keyboards.admin import canned_quick
from app.keyboards.common import nav
from app.utils.i18n import Tr, esc
from app.utils.notify import safe_send
from app.utils.states import AdminFlow
from app.utils.ui import show, toast

router = Router(name="admin_support")


@router.callback_query(F.data.startswith("adm:reply:"))
async def reply_start(call: CallbackQuery, state: FSMContext, repo: Repo, tr: Tr) -> None:
    raw = (call.data or "").split(":")[2]
    if not raw.isdigit():
        await toast(call)
        return
    user_id = int(raw)
    user = await repo.user_get(user_id)
    if not user:
        await toast(call, tr("adm_user_not_found"), alert=True)
        return

    thread = await repo.support_thread(user_id, limit=3)
    history = "\n".join(f"• {esc(item['body'][:200])}" for item in reversed(thread)) or "—"

    await state.set_state(AdminFlow.customer_message)
    await state.update_data(target_user=user_id, source="support")
    canned = await repo.canned_all()
    markup = canned_quick(tr, user_id, canned) if canned else nav(tr, back="adm:menu", cancel="adm:menu")
    await show(
        call,
        f"{tr('adm_customer_msg_ask')}\n\n<b>{esc(user.get('first_name') or '-')}</b> "
        f"<code>{user_id}</code>\n\n{history}",
        markup,
    )
    await toast(call)


@router.callback_query(F.data.startswith("adm:csend:"))
async def canned_send(call: CallbackQuery, repo: Repo, tr: Tr, user: dict[str, Any]) -> None:
    """إرسال رد جاهز بضغطة واحدة للعميل."""
    parts = (call.data or "").split(":")
    if len(parts) < 4 or not parts[2].isdigit() or not parts[3].isdigit():
        await toast(call)
        return
    user_id, canned_id = int(parts[2]), int(parts[3])
    items = await repo.canned_all()
    item = next((row for row in items if int(row["id"]) == canned_id), None)
    if not item:
        await toast(call, tr("order_not_found"), alert=True)
        return
    ok = await safe_send(call.bot, user_id, f"📩 {item['body']}")
    await repo.support_add(user_id, "out", item["body"], admin_id=user["tg_id"])
    await repo.log_action(user["tg_id"], "canned_reply", str(user_id), item["body"][:80])
    await toast(call, tr("adm_msg_sent") if ok else tr("adm_user_not_found"), alert=not ok)
