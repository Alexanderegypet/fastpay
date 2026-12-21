"""سحب الرصيد: منصة → محفظة الاستلام → مبلغ → طريقة الاستلام → تأكيد → مراجعة."""
from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.config import Config
from app.database.repo import KIND_WITHDRAW, STATUS_PENDING, Repo
from app.database.settings import Settings
from app.keyboards.admin import request_card
from app.keyboards.common import confirm_edit, nav, retry_menu
from app.keyboards.user import methods_kb, method_name, platform_name, platforms_kb
from app.utils.i18n import Tr, esc
from app.utils.money import fmt_money, quote_withdraw
from app.utils.notify import notify_admins
from app.utils.render import admin_card
from app.utils.states import Withdraw
from app.utils.ui import reply, show, toast
from app.utils.validators import (
    ACCOUNT_MAX_LEN,
    ACCOUNT_MIN_LEN,
    is_valid_account,
    normalize_digits,
    parse_amount,
)

logger = logging.getLogger(__name__)
router = Router(name="withdraw")


def _limits(settings: Settings) -> tuple[Decimal, Decimal]:
    return settings.get_float("min_withdraw", "100"), settings.get_float("max_withdraw", "15000")


def _quote(settings: Settings, amount: Decimal):
    return quote_withdraw(
        amount,
        settings.get_float("fee_percent_withdraw", "2"),
        settings.get_float("fee_fixed_withdraw", "0"),
    )


@router.callback_query(F.data == "menu:withdraw")
async def start_withdraw(
    call: CallbackQuery, state: FSMContext, repo: Repo, settings: Settings, tr: Tr
) -> None:
    user_id = call.from_user.id
    limit = settings.get_int("max_pending_requests", 3)
    open_count = await repo.count_open_requests(user_id)
    if open_count >= limit:
        await show(
            call,
            tr("limit_pending", count=open_count, support=settings.get_str("support_contact")),
            retry_menu(tr),
        )
        await toast(call)
        return

    platforms = await repo.platforms(active_only=True)
    if not platforms:
        await show(call, tr("wd_title") + "\n\n" + tr("adm_pending_empty"), retry_menu(tr))
        await toast(call)
        return

    await state.clear()
    await state.set_state(Withdraw.platform)
    await show(call, f"{tr('wd_title')}\n\n{tr('choose_platform')}", platforms_kb(tr, platforms, "wd:plat"))
    await toast(call)


@router.callback_query(F.data.startswith("wd:plat:"))
async def choose_platform(call: CallbackQuery, state: FSMContext, repo: Repo, tr: Tr) -> None:
    platform_id = int((call.data or "wd:plat:0").split(":")[2])
    platform = await repo.platform_get(platform_id)
    if not platform or not platform["is_active"]:
        await toast(call, tr("order_not_found"), alert=True)
        return
    await state.set_state(Withdraw.account)
    await state.update_data(platform_id=platform["id"], platform_name=platform_name(platform, tr.lang))
    await show(
        call,
        tr(
            "wd_account_ask",
            platform=esc(platform_name(platform, tr.lang)),
            min_len=ACCOUNT_MIN_LEN,
            max_len=ACCOUNT_MAX_LEN,
        ),
        nav(tr, back="menu:withdraw"),
    )
    await toast(call)


@router.message(Withdraw.account)
async def enter_account(message: Message, state: FSMContext, settings: Settings, tr: Tr) -> None:
    raw = normalize_digits(message.text)
    if not is_valid_account(raw):
        await reply(
            message,
            tr("account_invalid", min_len=ACCOUNT_MIN_LEN, max_len=ACCOUNT_MAX_LEN),
            nav(tr, back="menu:withdraw"),
        )
        return
    minimum, maximum = _limits(settings)
    await state.update_data(account=raw)
    await state.set_state(Withdraw.amount)
    await reply(
        message,
        tr("wd_amount_ask", min=fmt_money(minimum, tr.lang), max=fmt_money(maximum, tr.lang)),
        nav(tr, back="menu:withdraw"),
    )


@router.message(Withdraw.amount)
async def enter_amount(message: Message, state: FSMContext, settings: Settings, repo: Repo, tr: Tr) -> None:
    minimum, maximum = _limits(settings)
    amount = parse_amount(message.text)
    if amount is None or not (minimum <= amount <= maximum):
        await reply(
            message,
            tr("amount_invalid", min=fmt_money(minimum, tr.lang), max=fmt_money(maximum, tr.lang)),
            nav(tr, back="menu:withdraw"),
        )
        return
    await state.update_data(amount=str(amount))
    methods = await repo.methods(active_only=True)
    if not methods:
        await reply(message, tr("adm_pending_empty"), retry_menu(tr))
        return
    await state.set_state(Withdraw.method)
    await reply(message, tr("choose_method"), methods_kb(tr, methods, "wd:method", back="menu:withdraw"))


@router.callback_query(F.data.startswith("wd:method:"))
async def choose_method(call: CallbackQuery, state: FSMContext, repo: Repo, settings: Settings, tr: Tr) -> None:
    code = (call.data or "").split(":", 2)[2]
    method = await repo.method_get(code)
    if not method or not method["is_active"]:
        await toast(call, tr("order_not_found"), alert=True)
        return
    data = await state.get_data()
    amount = Decimal(str(data.get("amount", "0")))
    quote = _quote(settings, amount)
    await state.update_data(method_code=method["code"], method_name=method_name(method, tr.lang))
    await state.set_state(Withdraw.confirm)
    text = tr(
        "wd_summary",
        platform=esc(data.get("platform_name", "")),
        account=esc(data.get("account", "")),
        amount=fmt_money(quote.amount, tr.lang),
        fee=fmt_money(quote.fee, tr.lang),
        net=fmt_money(quote.net, tr.lang),
        method=esc(method_name(method, tr.lang)),
    )
    await show(call, text, confirm_edit(tr, "wd:ok", "wd:edit"))
    await toast(call)


@router.callback_query(F.data == "wd:edit")
async def edit_withdraw(call: CallbackQuery, state: FSMContext, settings: Settings, tr: Tr) -> None:
    minimum, maximum = _limits(settings)
    await state.set_state(Withdraw.amount)
    await show(
        call,
        tr("wd_amount_ask", min=fmt_money(minimum, tr.lang), max=fmt_money(maximum, tr.lang)),
        nav(tr, back="menu:withdraw"),
    )
    await toast(call)


@router.callback_query(F.data == "wd:ok")
async def confirm_withdraw(
    call: CallbackQuery,
    state: FSMContext,
    repo: Repo,
    settings: Settings,
    tr: Tr,
    cfg: Config,
    bot: Bot,
    user: dict[str, Any],
) -> None:
    data = await state.get_data()
    amount = Decimal(str(data.get("amount", "0")))
    if amount <= 0:
        await state.clear()
        await show(call, tr("cancelled"), retry_menu(tr))
        await toast(call)
        return

    limit = settings.get_int("max_pending_requests", 3)
    if await repo.count_open_requests(user["tg_id"]) >= limit:
        await state.clear()
        await show(
            call,
            tr("limit_pending", count=limit, support=settings.get_str("support_contact")),
            retry_menu(tr),
        )
        await toast(call)
        return

    quote = _quote(settings, amount)
    request = await repo.request_create(
        {
            "user_id": user["tg_id"],
            "kind": KIND_WITHDRAW,
            "platform_id": data.get("platform_id"),
            "platform_name": data.get("platform_name"),
            "account": data.get("account"),
            "amount": quote.amount,
            "fee": quote.fee,
            "total": quote.amount,
            "net": quote.net,
            "method_code": data.get("method_code"),
            "method_name": data.get("method_name"),
            "receive_account": data.get("account"),
            "status": STATUS_PENDING,
        }
    )
    if not request:
        await state.clear()
        await show(call, tr("error_generic", support=settings.get_str("support_contact")), retry_menu(tr))
        await toast(call)
        return

    await repo.money_log_add(
        request["ref"], user["tg_id"], "withdraw_requested", quote.net, STATUS_PENDING, note=data.get("method_code")
    )
    await state.clear()
    await show(
        call,
        tr(
            "wd_created",
            ref=esc(request["ref"]),
            net=fmt_money(quote.net, tr.lang),
            account=esc(request["account"]),
        ),
        retry_menu(tr, "menu:main"),
    )
    await toast(call)

    admin_tr = tr
    customer = await repo.user_get(user["tg_id"])
    card = admin_card(admin_tr, request, customer, None, cfg.timezone)
    await notify_admins(bot, cfg, card, request_card(admin_tr, request))
    logger.info("طلب سحب جديد %s من %s", request["ref"], user["tg_id"])
