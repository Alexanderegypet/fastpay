"""/start والقائمة الرئيسية واللغة والإلغاء والأخطاء."""
from __future__ import annotations

import logging
from typing import Any

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from app.config import Config
from app.database.repo import Repo
from app.database.settings import Settings
from app.keyboards.common import btn, lang_kb, main_menu, retry_menu
from app.utils.i18n import Tr, esc, lang_from_telegram
from app.utils.notify import safe_send
from app.utils.ui import reply, show, toast

logger = logging.getLogger(__name__)
router = Router(name="common")


def menu_for(tr: Tr, is_admin: bool) -> InlineKeyboardMarkup:
    markup = main_menu(tr)
    if is_admin:
        markup.inline_keyboard.append([btn("🛠 لوحة الأدمن" if tr.lang == "ar" else "🛠 Admin panel", "adm:menu")])
    return markup


async def send_menu(message: Message, tr: Tr, is_admin: bool, title_key: str = "menu_title") -> None:
    await reply(message, tr(title_key), menu_for(tr, is_admin))


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    command: CommandObject,
    state: FSMContext,
    tr: Tr,
    settings: Settings,
    repo: Repo,
    user: dict[str, Any],
    is_admin: bool,
    is_new_user: bool,
    bot: Bot,
    cfg: Config,
) -> None:
    await state.clear()

    payload = (command.args or "").strip()
    if payload.startswith("ref_") and is_new_user:
        try:
            referrer_id = int(payload[4:])
        except ValueError:
            referrer_id = 0
        if referrer_id and await repo.user_set_referrer(user["tg_id"], referrer_id):
            bonus = settings.get_str("referral_bonus", "0")
            await safe_send(bot, referrer_id, tr("ref_new_invite", bonus=f"{bonus} ج.م"))

    extra = settings.content("welcome", tr.lang)
    text = f"{tr('brand')}\n\n{tr('welcome')}"
    if extra:
        text += f"\n\n{extra}"
    await reply(message, text, menu_for(tr, is_admin))


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext, tr: Tr, is_admin: bool) -> None:
    await state.clear()
    await send_menu(message, tr, is_admin)


@router.callback_query(F.data == "menu:main")
async def cb_main(call: CallbackQuery, state: FSMContext, tr: Tr, is_admin: bool) -> None:
    await state.clear()
    await show(call, tr("menu_title"), menu_for(tr, is_admin))
    await toast(call)


@router.callback_query(F.data == "menu:lang")
async def cb_lang(call: CallbackQuery, tr: Tr) -> None:
    await show(call, tr("lang_title"), lang_kb(tr))
    await toast(call)


@router.callback_query(F.data.startswith("lang:"))
async def cb_set_lang(
    call: CallbackQuery, repo: Repo, user: dict[str, Any], is_admin: bool
) -> None:
    lang = (call.data or "lang:ar").split(":", 1)[1]
    lang = lang if lang in {"ar", "en"} else "ar"
    await repo.user_set_lang(user["tg_id"], lang)
    from app.utils.i18n import for_lang

    tr = for_lang(lang)
    await toast(call, tr("lang_changed"))
    await show(call, tr("menu_title"), menu_for(tr, is_admin))


@router.callback_query(F.data == "flow:cancel")
async def cb_cancel(call: CallbackQuery, state: FSMContext, tr: Tr, is_admin: bool) -> None:
    await state.clear()
    await show(call, tr("cancelled"), menu_for(tr, is_admin))
    await toast(call)


@router.callback_query(F.data == "noop")
async def cb_noop(call: CallbackQuery) -> None:
    await toast(call)


@router.message(Command("admin"))
async def cmd_admin_denied(message: Message, tr: Tr, is_admin: bool) -> None:
    """لو وصل هنا يبقى مش أدمن (الأدمن بيتعامل معاه راوتر الأدمن)."""
    if is_admin:
        return
    await reply(message, tr("adm_no_access"))


@router.callback_query(F.data.startswith("adm:"))
async def cb_admin_denied(call: CallbackQuery, tr: Tr) -> None:
    """أي حد مش أدمن يدوس على أزرار اللوحة: رفض واضح من السيرفر."""
    await toast(call, tr("adm_no_access"), alert=True)


@router.message(Command("id"))
async def cmd_id(message: Message) -> None:
    if message.from_user:
        await reply(message, f"<code>{message.from_user.id}</code>")


async def on_error(event: Any, bot: Bot, tr: Tr, settings: Settings, **_: Any) -> None:
    """أي exception غير متوقع: نسجله ونطمن العميل برسالة عربية + زرار محاولة تانية."""
    logger.exception("خطأ غير متوقع", exc_info=True)
    support = settings.get_str("support_contact", "@FastPaySupport")
    text = tr("error_generic", support=support)
    markup = retry_menu(tr)
    try:
        if isinstance(event, CallbackQuery):
            await toast(event, "⚠️", alert=False)
            if event.message:
                await event.message.answer(text, reply_markup=markup)
        elif isinstance(event, Message):
            await event.answer(text, reply_markup=markup)
    except TelegramBadRequest:
        pass
