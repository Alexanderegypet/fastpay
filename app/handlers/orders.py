"""طلباتي: آخر الطلبات + تفاصيل كل طلب."""
from __future__ import annotations

from typing import Any

from aiogram import F, Router
from aiogram.types import CallbackQuery

from app.config import Config
from app.database.repo import Repo
from app.keyboards.common import back_only, retry_menu
from app.keyboards.user import order_detail_kb, orders_kb
from app.utils.i18n import Tr, esc
from app.utils.render import customer_detail
from app.utils.ui import show, toast

router = Router(name="orders")


@router.callback_query(F.data == "menu:orders")
async def list_orders(call: CallbackQuery, repo: Repo, tr: Tr, user: dict[str, Any]) -> None:
    requests = await repo.requests_for_user(user["tg_id"], limit=10)
    if not requests:
        await show(call, f"{tr('orders_title')}\n\n{tr('orders_empty')}", retry_menu(tr))
        await toast(call)
        return
    await show(call, tr("orders_title"), orders_kb(tr, requests))
    await toast(call)


@router.callback_query(F.data.startswith("ord:"))
async def order_detail(call: CallbackQuery, repo: Repo, tr: Tr, user: dict[str, Any], cfg: Config) -> None:
    raw = (call.data or "ord:0").split(":")[1]
    if not raw.isdigit():
        await toast(call, tr("order_not_found"), alert=True)
        return
    request = await repo.request_get(int(raw))
    if not request or request["user_id"] != user["tg_id"]:
        await toast(call, tr("order_not_found"), alert=True)
        return
    await show(call, customer_detail(tr, request, cfg.timezone), order_detail_kb(tr))
    await toast(call)
