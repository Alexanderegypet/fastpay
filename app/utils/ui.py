"""مساعدات عرض الرسائل (تعديل رسالة نصية أو صورة، وإلا نرسل رسالة جديدة)."""
from __future__ import annotations

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message


async def show(call: CallbackQuery, text: str, markup: InlineKeyboardMarkup | None = None) -> None:
    message = call.message
    if message is None:
        return
    try:
        await message.edit_text(text, reply_markup=markup)
        return
    except TelegramBadRequest as exc:
        if "message is not modified" in str(exc):
            return
    try:
        await message.edit_caption(caption=text, reply_markup=markup)
        return
    except TelegramBadRequest:
        pass
    await message.answer(text, reply_markup=markup)


async def reply(message: Message, text: str, markup: InlineKeyboardMarkup | None = None) -> Message | None:
    try:
        return await message.answer(text, reply_markup=markup)
    except TelegramBadRequest:
        return None


async def toast(call: CallbackQuery, text: str = "", alert: bool = False) -> None:
    try:
        await call.answer(text[:190] if text else None, show_alert=alert)
    except TelegramBadRequest:
        pass
