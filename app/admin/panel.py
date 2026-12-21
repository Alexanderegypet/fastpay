"""لوحة الأدمن: القائمة، الطلبات، التأكيد/الرفض، الرسائل، الإحصائيات، النسخ الاحتياطي."""
from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.config import Config
from app.database.backup import backup_now
from app.database.core import Database
from app.database.repo import (
    OPEN_STATUSES,
    STATUS_DONE,
    STATUS_REJECTED,
    Repo,
)
from app.database.settings import Settings
from app.database import stats as stats_mod
from app.keyboards.admin import REJECT_REASONS, admin_back, admin_menu, pending_list, reject_reasons, request_card
from app.keyboards.common import nav, retry_menu
from app.utils import images
from app.utils.i18n import Tr, esc, for_lang
from app.utils.money import fmt_money
from app.utils.notify import safe_send
from app.utils.render import admin_card, status_label
from app.utils.states import AdminFlow
from app.utils.ui import reply, show, toast

logger = logging.getLogger(__name__)
router = Router(name="admin_panel")


async def show_menu(call: CallbackQuery, repo: Repo, tr: Tr) -> None:
    pending = await repo.requests_pending_count()
    await show(call, tr("adm_menu"), admin_menu(tr, pending))


@router.message(Command("admin"))
async def cmd_admin(message: Message, repo: Repo, tr: Tr, state: FSMContext) -> None:
    await state.clear()
    pending = await repo.requests_pending_count()
    await reply(message, tr("adm_menu"), admin_menu(tr, pending))


@router.callback_query(F.data == "adm:menu")
async def cb_menu(call: CallbackQuery, repo: Repo, tr: Tr, state: FSMContext) -> None:
    await state.clear()
    await show_menu(call, repo, tr)
    await toast(call)


@router.callback_query(F.data == "adm:pending")
async def cb_pending(call: CallbackQuery, repo: Repo, tr: Tr) -> None:
    requests = await repo.requests_pending(limit=20)
    if not requests:
        await show(call, tr("adm_pending_empty"), admin_back(tr))
        await toast(call)
        return
    await show(call, tr("adm_pending_title", count=len(requests)), pending_list(tr, requests))
    await toast(call)


@router.callback_query(F.data.startswith("adm:req:"))
async def cb_request(
    call: CallbackQuery,
    repo: Repo,
    tr: Tr,
    cfg: Config,
    state: FSMContext,
    settings: Settings,
) -> None:
    parts = (call.data or "").split(":")
    if len(parts) < 3 or not parts[2].isdigit():
        await toast(call, tr("order_not_found"), alert=True)
        return
    request_id = int(parts[2])
    action = parts[3] if len(parts) > 3 else ""

    request = await repo.request_get(request_id)
    if not request:
        await toast(call, tr("order_not_found"), alert=True)
        return

    if not action:
        customer = await repo.user_get(request["user_id"])
        card = admin_card(tr, request, customer, request.get("duplicate_of"), cfg.timezone)
        await show(call, card, request_card(tr, request))
        await toast(call)
        return

    if action == "ok":
        if request["kind"] == "withdraw":
            await state.set_state(AdminFlow.proof_upload)
            await state.update_data(request_id=request_id)
            await show(call, tr("adm_ask_proof"), nav(tr, back="adm:pending", cancel="adm:req:%d" % request_id))
            await toast(call)
            return
        await _approve_topup(call, repo, tr, request, call.from_user.id, state, settings)
        return

    if action == "no":
        if request["status"] not in OPEN_STATUSES:
            await toast(call, tr("adm_req_already", status=status_label(tr, request["status"])), alert=True)
            return
        await state.update_data(request_id=request_id)
        await state.set_state(AdminFlow.reject_reason)
        await show(call, f"{tr('adm_reject_ask')}\n\n{tr('adm_reject_quick')}", reject_reasons(tr, request_id))
        await toast(call)
        return

    if action == "msg":
        await state.set_state(AdminFlow.customer_message)
        await state.update_data(target_user=request["user_id"], request_id=request_id, source="request")
        await show(call, tr("adm_customer_msg_ask"), nav(tr, back=f"adm:req:{request_id}", cancel=f"adm:req:{request_id}"))
        await toast(call)
        return

    await toast(call)


async def _approve_topup(
    call: CallbackQuery,
    repo: Repo,
    tr: Tr,
    request: dict[str, Any],
    admin_id: int,
    state: FSMContext,
    settings: Settings,
) -> None:
    if request["status"] not in OPEN_STATUSES:
        await toast(call, tr("adm_req_already", status=status_label(tr, request["status"])), alert=True)
        return
    await repo.request_set_status(request["id"], STATUS_DONE, admin_id=admin_id)
    await repo.money_log_add(
        request["ref"], request["user_id"], "topup_approved", request["total"], STATUS_DONE, admin_id=admin_id
    )
    await repo.log_action(admin_id, "approve_topup", request["ref"], str(request["total"]))
    await state.clear()

    customer = await repo.user_get(request["user_id"]) or {}
    customer_tr = for_lang(customer.get("lang") or "ar")
    await safe_send(
        call.bot,
        request["user_id"],
        customer_tr(
            "tu_done_customer",
            amount=fmt_money(request["amount"], customer_tr.lang),
            platform=esc(request.get("platform_name") or "-"),
            account=esc(request["account"]),
            ref=esc(request["ref"]),
        ),
    )
    await _award_referral(call.bot, repo, settings, request, customer)
    await show(call, f"{tr('adm_confirmed')}\n\n{esc(request['ref'])}", admin_back(tr))
    await toast(call, tr("adm_confirmed"))
    logger.info("تأكيد شحن %s بواسطة %s", request["ref"], admin_id)


async def _award_referral(
    bot: Bot, repo: Repo, settings: Settings, request: dict[str, Any], customer: dict[str, Any]
) -> None:
    """أول شحن ناجح لعميل جاي من لينك دعوة: البونص للطرفين."""
    referrer_id = customer.get("referred_by")
    if not referrer_id or customer.get("referral_rewarded"):
        return
    bonus = settings.get_float("referral_bonus", "0")
    if bonus <= 0:
        return

    await repo.referral_add(int(referrer_id), customer["tg_id"], bonus, request["id"])
    await repo.money_log_add(
        request["ref"], int(referrer_id), "referral_bonus_referrer", bonus, STATUS_DONE, note=str(customer["tg_id"])
    )
    await repo.money_log_add(
        request["ref"], customer["tg_id"], "referral_bonus_invited", bonus, STATUS_DONE, note=str(referrer_id)
    )
    await repo.user_reward_referral(customer["tg_id"])

    referrer = await repo.user_get(int(referrer_id)) or {}
    referrer_tr = for_lang(referrer.get("lang") or "ar")
    await safe_send(bot, int(referrer_id), referrer_tr("ref_bonus_earned", bonus=fmt_money(bonus, referrer_tr.lang)))
    customer_tr = for_lang(customer.get("lang") or "ar")
    await safe_send(bot, customer["tg_id"], customer_tr("ref_bonus_invited", bonus=fmt_money(bonus, customer_tr.lang)))
    await repo.log_action(0, "referral_bonus", request["ref"], f"{referrer_id}->{customer['tg_id']}")


@router.message(AdminFlow.proof_upload, F.photo | F.document)
async def withdrawal_proof(
    message: Message, state: FSMContext, repo: Repo, tr: Tr, cfg: Config, user: dict[str, Any]
) -> None:
    data = await state.get_data()
    request = await repo.request_get(int(data.get("request_id") or 0))
    if not request:
        await state.clear()
        await reply(message, tr("order_not_found"), retry_menu(tr, "adm:menu"))
        return

    max_mb = cfg.max_upload_mb
    file_id = message.photo[-1].file_id if message.photo else (message.document.file_id if message.document else None)
    if not file_id:
        await reply(message, tr("proof_not_image"), nav(tr, back="adm:pending"))
        return
    if message.document and not (message.document.mime_type or "").startswith("image/"):
        await reply(message, tr("proof_not_image"), nav(tr, back="adm:pending"))
        return
    try:
        buffer = await message.bot.download(file_id)
        payload = buffer.getvalue() if buffer else b""
    except Exception:  # noqa: BLE001
        await reply(message, tr("proof_failed"), nav(tr, back="adm:pending"))
        return
    if not payload or not images.size_ok(len(payload), max_mb) or not images.is_image(payload):
        await reply(message, tr("proof_not_image"), nav(tr, back="adm:pending"))
        return

    await repo.request_attach_admin_proof(request["id"], file_id)
    await repo.request_set_status(request["id"], STATUS_DONE, admin_id=user["tg_id"])
    await repo.money_log_add(
        request["ref"], request["user_id"], "withdraw_executed", request["net"], STATUS_DONE, admin_id=user["tg_id"]
    )
    await repo.log_action(user["tg_id"], "execute_withdraw", request["ref"], str(request["net"]))
    await state.clear()

    customer = await repo.user_get(request["user_id"]) or {}
    customer_tr = for_lang(customer.get("lang") or "ar")
    text = customer_tr(
        "wd_done_customer",
        net=fmt_money(request["net"], customer_tr.lang),
        account=esc(request["account"]),
        ref=esc(request["ref"]),
    )
    await safe_send(message.bot, request["user_id"], text, photo=file_id)
    await reply(message, f"{tr('adm_confirmed')}\n\n{esc(request['ref'])}", admin_back(tr))


@router.message(AdminFlow.proof_upload)
async def withdrawal_proof_wrong(message: Message, tr: Tr) -> None:
    await reply(message, tr("proof_not_image"), nav(tr, back="adm:pending"))


@router.callback_query(F.data.startswith("adm:reason:"))
async def cb_quick_reason(
    call: CallbackQuery, repo: Repo, tr: Tr, state: FSMContext, user: dict[str, Any], settings: Settings
) -> None:
    parts = (call.data or "").split(":")
    if len(parts) < 4 or not parts[2].isdigit() or not parts[3].isdigit():
        await toast(call)
        return
    request_id, index = int(parts[2]), int(parts[3])
    if index >= len(REJECT_REASONS):
        await toast(call)
        return
    request = await repo.request_get(request_id)
    if not request:
        await toast(call, tr("order_not_found"), alert=True)
        return
    await _reject(call, repo, tr, settings, request, REJECT_REASONS[index][1], user["tg_id"], state)


@router.message(AdminFlow.reject_reason)
async def typed_reason(
    message: Message, repo: Repo, tr: Tr, state: FSMContext, user: dict[str, Any], settings: Settings
) -> None:
    reason = (message.text or "").strip()
    if not reason:
        await reply(message, tr("adm_reject_ask"), nav(tr, back="adm:pending"))
        return
    data = await state.get_data()
    request = await repo.request_get(int(data.get("request_id") or 0))
    if not request:
        await state.clear()
        await reply(message, tr("order_not_found"), retry_menu(tr, "adm:menu"))
        return
    await _reject(message, repo, tr, settings, request, reason[:300], user["tg_id"], state)


async def _reject(
    event: Message | CallbackQuery,
    repo: Repo,
    tr: Tr,
    settings: Settings,
    request: dict[str, Any],
    reason: str,
    admin_id: int,
    state: FSMContext,
) -> None:
    if request["status"] not in OPEN_STATUSES:
        if isinstance(event, CallbackQuery):
            await toast(event, tr("adm_req_already", status=status_label(tr, request["status"])), alert=True)
        else:
            await reply(event, tr("adm_req_already", status=status_label(tr, request["status"])), admin_back(tr))
        return

    await repo.request_set_status(request["id"], STATUS_REJECTED, admin_id=admin_id, reason=reason)
    await repo.money_log_add(
        request["ref"], request["user_id"], "rejected", request["amount"], STATUS_REJECTED, admin_id=admin_id, note=reason
    )
    await repo.log_action(admin_id, "reject_request", request["ref"], reason)
    await state.clear()

    customer = await repo.user_get(request["user_id"]) or {}
    customer_tr = for_lang(customer.get("lang") or "ar")
    await safe_send(
        event.bot,
        request["user_id"],
        customer_tr(
            "req_rejected_customer",
            ref=esc(request["ref"]),
            reason=esc(reason),
            support=settings.get_str("support_contact", "@FastPaySupport"),
        ),
    )

    text = f"❌ {tr('adm_btn_reject')}\n\n<code>{esc(request['ref'])}</code>"
    if isinstance(event, CallbackQuery):
        await show(event, text, admin_back(tr))
        await toast(event)
    else:
        await reply(event, text, admin_back(tr))


@router.message(AdminFlow.customer_message)
async def admin_customer_message(
    message: Message, repo: Repo, tr: Tr, state: FSMContext, user: dict[str, Any]
) -> None:
    body = (message.text or "").strip()
    if not body:
        await reply(message, tr("adm_customer_msg_ask"), nav(tr, back="adm:pending"))
        return
    data = await state.get_data()
    target = int(data.get("target_user") or 0)
    if not target:
        await state.clear()
        await reply(message, tr("adm_user_not_found"), admin_back(tr))
        return

    customer = await repo.user_get(target) or {}
    customer_tr = for_lang(customer.get("lang") or "ar")
    ok = await safe_send(message.bot, target, f"📩 {body}")
    await repo.support_add(target, "out", body, admin_id=user["tg_id"])
    await repo.log_action(user["tg_id"], "message_customer", str(target), body[:120])
    await state.clear()
    await reply(message, tr("adm_msg_sent") if ok else tr("adm_user_not_found"), admin_back(tr))


@router.callback_query(F.data == "adm:stats")
async def cb_stats(call: CallbackQuery, db: Database, tr: Tr) -> None:
    data = await stats_mod.overview(db)
    text = tr(
        "adm_stats",
        today=data["today"],
        month=data["month"],
        total_topup=fmt_money(data["total_topup"], tr.lang),
        total_withdraw=fmt_money(data["total_withdraw"], tr.lang),
        customers=data["customers"],
        top_platform=esc(data["top_platform"]),
        top_method=esc(data["top_method"]),
        pending=data["pending"],
    )
    await show(call, text, admin_back(tr))
    await toast(call)


@router.callback_query(F.data == "adm:backup")
async def cb_backup(call: CallbackQuery, db: Database, tr: Tr, settings: Settings, cfg: Config) -> None:
    path = await backup_now(db, keep=cfg.backup_keep)
    if path is None:
        await show(call, tr("adm_backup_failed"), admin_back(tr))
    else:
        await show(call, tr("adm_backup_done", path=str(path)), admin_back(tr))
    await toast(call)


@router.callback_query(F.data.startswith("adm:user:"))
async def cb_user_info(call: CallbackQuery, db: Database, tr: Tr) -> None:
    raw = (call.data or "").split(":")[2]
    if not raw.isdigit():
        await toast(call)
        return
    summary = await stats_mod.user_summary(db, int(raw))
    if not summary:
        await toast(call, tr("adm_user_not_found"), alert=True)
        return
    username = f"@{summary['username']}" if summary.get("username") else "-"
    text = tr(
        "adm_search_user",
        name=esc(summary.get("first_name") or "-"),
        username=esc(username),
        tg_id=summary["tg_id"],
        count=summary["requests_count"],
        banned=("✅" if summary.get("is_banned") else "❌"),
    )
    await show(call, text, admin_back(tr))
    await toast(call)
