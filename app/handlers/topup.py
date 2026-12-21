"""شحن الرصيد: منصة → رقم حساب → مبلغ → طريقة دفع → إثبات تحويل → مراجعة الأدمن."""
from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.config import Config
from app.database.repo import KIND_TOPUP, STATUS_AWAITING, STATUS_EXPIRED, Repo
from app.database.settings import Settings
from app.keyboards.admin import request_card
from app.keyboards.common import confirm_edit, nav, retry_menu, with_nav
from app.keyboards.user import amounts_kb, methods_kb, method_name, platform_name, platforms_kb
from app.utils import images
from app.utils.clock import iso_after, parse_iso, to_iso
from app.utils.i18n import Tr, esc, for_lang
from app.utils.money import fmt_dt, fmt_money, money, quote_topup
from app.utils.notify import notify_admins, safe_send
from app.utils.render import admin_card
from app.utils.states import TopUp
from app.utils.ui import reply, show, toast
from app.utils.validators import (
    ACCOUNT_MAX_LEN,
    ACCOUNT_MIN_LEN,
    is_valid_account,
    normalize_digits,
    parse_amount,
)

logger = logging.getLogger(__name__)
router = Router(name="topup")

PRESETS = (Decimal("50"), Decimal("100"), Decimal("200"), Decimal("500"), Decimal("1000"))


def _limits(settings: Settings) -> tuple[Decimal, Decimal]:
    return settings.get_float("min_topup", "50"), settings.get_float("max_topup", "20000")


def _quote(settings: Settings, amount: Decimal):
    return quote_topup(
        amount,
        settings.get_float("fee_percent_topup", "0"),
        settings.get_float("fee_fixed_topup", "0"),
        settings.get_float("bonus_percent_topup", "0"),
    )


@router.callback_query(F.data == "menu:topup")
async def start_topup(call: CallbackQuery, state: FSMContext, repo: Repo, settings: Settings, tr: Tr) -> None:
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
        await show(call, tr("tu_title") + "\n\n" + tr("adm_pending_empty"), retry_menu(tr))
        await toast(call)
        return

    await state.clear()
    await state.set_state(TopUp.platform)
    await show(call, f"{tr('tu_title')}\n\n{tr('choose_platform')}", platforms_kb(tr, platforms, "tu:plat"))
    await toast(call)


@router.callback_query(F.data.startswith("tu:plat:"))
async def choose_platform(
    call: CallbackQuery, state: FSMContext, repo: Repo, settings: Settings, tr: Tr
) -> None:
    platform_id = int((call.data or "tu:plat:0").split(":")[2])
    platform = await repo.platform_get(platform_id)
    if not platform or not platform["is_active"]:
        await toast(call, tr("order_not_found"), alert=True)
        return
    await state.set_state(TopUp.account)
    await state.update_data(platform_id=platform["id"], platform_name=platform_name(platform, tr.lang))
    await show(
        call,
        tr(
            "tu_account_ask",
            platform=esc(platform_name(platform, tr.lang)),
            min_len=ACCOUNT_MIN_LEN,
            max_len=ACCOUNT_MAX_LEN,
        ),
        nav(tr, back="menu:topup"),
    )
    await toast(call)


@router.message(TopUp.account)
async def enter_account(message: Message, state: FSMContext, tr: Tr) -> None:
    raw = normalize_digits(message.text)
    if not is_valid_account(raw):
        await reply(
            message,
            tr("account_invalid", min_len=ACCOUNT_MIN_LEN, max_len=ACCOUNT_MAX_LEN),
            nav(tr, back="menu:topup"),
        )
        return
    await state.update_data(account=raw)
    await state.set_state(TopUp.account_confirm)
    await reply(message, tr("account_confirm", account=esc(raw)), confirm_edit(tr, "tu:acc:ok", "tu:acc:edit"))


@router.callback_query(F.data == "tu:acc:edit")
async def edit_account(call: CallbackQuery, state: FSMContext, tr: Tr) -> None:
    data = await state.get_data()
    await state.set_state(TopUp.account)
    await show(
        call,
        tr(
            "tu_account_ask",
            platform=esc(data.get("platform_name", "")),
            min_len=ACCOUNT_MIN_LEN,
            max_len=ACCOUNT_MAX_LEN,
        ),
        nav(tr, back="menu:topup"),
    )
    await toast(call)


@router.callback_query(F.data == "tu:acc:ok")
async def account_ok(call: CallbackQuery, state: FSMContext, settings: Settings, tr: Tr) -> None:
    minimum, maximum = _limits(settings)
    await state.set_state(TopUp.amount)
    presets = [p for p in PRESETS if minimum <= p <= maximum]
    markup = amounts_kb(tr, presets, "tu:amt") if presets else nav(tr, back="menu:topup")
    await show(call, tr("tu_amount_ask", min=fmt_money(minimum, tr.lang), max=fmt_money(maximum, tr.lang)), markup)
    await toast(call)


async def _amount_summary(call_or_message: Any, state: FSMContext, settings: Settings, tr: Tr, amount: Decimal) -> None:
    quote = _quote(settings, amount)
    await state.update_data(amount=str(amount))
    text = tr(
        "tu_summary",
        platform=esc((await state.get_data()).get("platform_name", "")),
        account=esc((await state.get_data()).get("account", "")),
        amount=fmt_money(quote.amount, tr.lang),
        fee=fmt_money(quote.fee, tr.lang),
        bonus=fmt_money(quote.bonus, tr.lang),
        total=fmt_money(quote.total, tr.lang),
        credited=fmt_money(quote.credited, tr.lang),
    )
    markup = confirm_edit(tr, "tu:ok", "tu:amt:edit")
    if isinstance(call_or_message, CallbackQuery):
        await show(call_or_message, text, markup)
    else:
        await reply(call_or_message, text, markup)


@router.callback_query(F.data.startswith("tu:amt:"))
async def quick_amount(call: CallbackQuery, state: FSMContext, settings: Settings, tr: Tr) -> None:
    raw = (call.data or "").split(":")[2]
    if raw == "edit":
        minimum, maximum = _limits(settings)
        await state.set_state(TopUp.amount)
        presets = [p for p in PRESETS if minimum <= p <= maximum]
        markup = amounts_kb(tr, presets, "tu:amt") if presets else nav(tr, back="menu:topup")
        await show(
            call,
            tr("tu_amount_ask", min=fmt_money(minimum, tr.lang), max=fmt_money(maximum, tr.lang)),
            markup,
        )
        await toast(call)
        return

    amount = parse_amount(raw)
    minimum, maximum = _limits(settings)
    if amount is None or not (minimum <= amount <= maximum):
        await toast(call, tr("amount_invalid", min=fmt_money(minimum, tr.lang), max=fmt_money(maximum, tr.lang)), True)
        return
    await _amount_summary(call, state, settings, tr, amount)
    await toast(call)


@router.message(TopUp.amount)
async def enter_amount(message: Message, state: FSMContext, settings: Settings, tr: Tr) -> None:
    minimum, maximum = _limits(settings)
    amount = parse_amount(message.text)
    if amount is None or not (minimum <= amount <= maximum):
        await reply(
            message,
            tr("amount_invalid", min=fmt_money(minimum, tr.lang), max=fmt_money(maximum, tr.lang)),
            nav(tr, back="menu:topup"),
        )
        return
    await _amount_summary(message, state, settings, tr, amount)


@router.callback_query(F.data == "tu:ok")
async def amount_ok(call: CallbackQuery, state: FSMContext, repo: Repo, tr: Tr) -> None:
    methods = await repo.methods(active_only=True)
    if not methods:
        await show(call, tr("adm_pending_empty"), retry_menu(tr))
        await toast(call)
        return
    await state.set_state(TopUp.method)
    await show(call, f"{tr('choose_method')}", methods_kb(tr, methods, "tu:method", back="menu:topup"))
    await toast(call)


@router.callback_query(F.data.startswith("tu:method:"))
async def choose_method(
    call: CallbackQuery,
    state: FSMContext,
    repo: Repo,
    settings: Settings,
    tr: Tr,
    cfg: Config,
    bot: Bot,
    user: dict[str, Any],
) -> None:
    code = (call.data or "").split(":", 2)[2]
    method = await repo.method_get(code)
    account = await repo.account_for(code)
    if not method or not method["is_active"] or not account:
        await toast(call, tr("order_not_found"), alert=True)
        return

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
    minutes = settings.get_int("payment_window_minutes", 15)
    expires_at = iso_after(minutes=minutes)
    request = await repo.request_create(
        {
            "user_id": user["tg_id"],
            "kind": KIND_TOPUP,
            "platform_id": data.get("platform_id"),
            "platform_name": data.get("platform_name"),
            "account": data.get("account"),
            "amount": quote.amount,
            "fee": quote.fee,
            "bonus": quote.bonus,
            "total": quote.total,
            "net": quote.credited,
            "method_code": method["code"],
            "method_name": method_name(method, tr.lang),
            "receive_account": account["account_number"],
            "status": STATUS_AWAITING,
            "expires_at": expires_at,
        }
    )
    if not request:
        await state.clear()
        await show(call, tr("error_generic", support=settings.get_str("support_contact")), retry_menu(tr))
        await toast(call)
        return

    await repo.money_log_add(
        request["ref"], user["tg_id"], "topup_requested", quote.total, STATUS_AWAITING, note=method["code"]
    )
    await state.update_data(request_id=request["id"], ref=request["ref"])
    await state.set_state(TopUp.proof)

    deadline = fmt_dt(parse_iso(expires_at), cfg.timezone, tr.lang)
    holder = f"👤 {esc(account['holder_name'])}" if account.get("holder_name") else ""
    text = tr(
        "tu_pay_info",
        total=fmt_money(quote.total, tr.lang),
        method=esc(method_name(method, tr.lang)),
        number=esc(account["account_number"]),
        holder=holder,
        ref=esc(request["ref"]),
        minutes=minutes,
        deadline=deadline,
    )
    await show(call, text, nav(tr, back="menu:main"))
    await toast(call)


async def _handle_proof(
    message: Message,
    state: FSMContext,
    repo: Repo,
    settings: Settings,
    tr: Tr,
    cfg: Config,
    bot: Bot,
    user: dict[str, Any],
) -> None:
    data = await state.get_data()
    request_id = int(data.get("request_id") or 0)
    request = await repo.request_get(request_id)
    if not request or request["user_id"] != user["tg_id"]:
        await state.clear()
        await reply(message, tr("order_not_found"), retry_menu(tr))
        return
    if request["status"] == STATUS_EXPIRED:
        await state.clear()
        await reply(message, tr("tu_expired"), retry_menu(tr))
        return
    if request["status"] != STATUS_AWAITING:
        await state.clear()
        await reply(message, tr("tu_created", **{
            "ref": esc(request["ref"]),
            "platform": esc(request.get("platform_name") or "-"),
            "account": esc(request["account"]),
            "amount": fmt_money(request["amount"], tr.lang),
            "total": fmt_money(request["total"], tr.lang),
        }), retry_menu(tr))
        return

    max_mb = cfg.max_upload_mb
    file_id: str | None = None
    declared_size = 0

    if message.photo:
        file_id = message.photo[-1].file_id
        declared_size = message.photo[-1].file_size or 0
    elif message.document:
        document = message.document
        if not (document.mime_type or "").startswith("image/"):
            await reply(message, tr("proof_not_image"), nav(tr, back="menu:main"))
            return
        file_id = document.file_id
        declared_size = document.file_size or 0
    else:
        await reply(message, tr("proof_not_image"), nav(tr, back="menu:main"))
        return

    if not images.size_ok(declared_size, max_mb):
        await reply(message, tr("proof_too_big", max_mb=max_mb), nav(tr, back="menu:main"))
        return

    try:
        buffer = await bot.download(file_id)
        payload = buffer.getvalue() if buffer else b""
    except Exception:  # noqa: BLE001
        logger.exception("فشل تحميل الصورة")
        await reply(message, tr("proof_failed"), retry_menu(tr))
        return

    if not payload:
        await reply(message, tr("proof_failed"), retry_menu(tr))
        return
    if not images.size_ok(len(payload), max_mb):
        await reply(message, tr("proof_too_big", max_mb=max_mb), nav(tr, back="menu:main"))
        return
    if not images.is_image(payload):
        await reply(message, tr("proof_not_image"), nav(tr, back="menu:main"))
        return

    proof_hash = images.sha256_hex(payload)
    duplicate = await repo.find_by_proof_hash(proof_hash)
    duplicate_ref = duplicate["ref"] if duplicate and duplicate["id"] != request["id"] else None

    await repo.request_attach_proof(request["id"], file_id, proof_hash)
    if duplicate_ref:
        await repo.db.execute(
            "UPDATE requests SET duplicate_of = ? WHERE id = ?", (duplicate_ref, request["id"])
        )
    request = await repo.request_get(request["id"]) or request

    await state.clear()
    await reply(
        message,
        tr(
            "tu_created",
            ref=esc(request["ref"]),
            platform=esc(request.get("platform_name") or "-"),
            account=esc(request["account"]),
            amount=fmt_money(request["amount"], tr.lang),
            total=fmt_money(request["total"], tr.lang),
        ),
        None,
    )

    admin_tr = for_lang("ar")  # كارت الأدمن بالعربي دايمًا
    customer = await repo.user_get(user["tg_id"])
    card = admin_card(admin_tr, request, customer, duplicate_ref, cfg.timezone)
    await notify_admins(bot, cfg, card, request_card(admin_tr, request), photo=file_id)
    if duplicate_ref:
        await notify_admins(
            bot,
            cfg,
            admin_tr("adm_dup_flag", ref=esc(duplicate_ref)) + f"\n<code>{esc(request['ref'])}</code>",
        )
    logger.info("طلب شحن جديد %s من %s", request["ref"], user["tg_id"])


@router.message(TopUp.proof)
async def proof_message(
    message: Message,
    state: FSMContext,
    repo: Repo,
    settings: Settings,
    tr: Tr,
    cfg: Config,
    bot: Bot,
    user: dict[str, Any],
) -> None:
    await _handle_proof(message, state, repo, settings, tr, cfg, bot, user)
