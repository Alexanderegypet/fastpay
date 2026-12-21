"""آخر محطة: أي رسالة مش مفهومة ترد عليها برسالة واضحة وزرار محاولة (مفيش شاشة فاضية)."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from app.keyboards.common import retry_menu
from app.utils.i18n import Tr
from app.utils.ui import reply, toast

router = Router(name="fallback")


@router.message(F.photo | F.document | F.video | F.voice | F.audio | F.sticker)
async def other_media(message: Message, tr: Tr) -> None:
    await reply(message, tr("proof_not_image"), retry_menu(tr))


@router.message()
async def unknown_text(message: Message, tr: Tr) -> None:
    await reply(message, tr("unknown_input"), retry_menu(tr))


@router.callback_query()
async def unknown_callback(call: CallbackQuery, tr: Tr) -> None:
    await toast(call, tr("unknown_input"), alert=False)
