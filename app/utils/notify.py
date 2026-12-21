"""إرسال آمن: مفيش exception بيوقع البوت، وكل فشل بيتسجل."""
from __future__ import annotations

import logging
from typing import Any

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError
from aiogram.types import InlineKeyboardMarkup

from app.config import Config

logger = logging.getLogger(__name__)


async def safe_send(
    bot: Bot,
    chat_id: int,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    photo: str | None = None,
) -> bool:
    try:
        if photo:
            await bot.send_photo(chat_id=chat_id, photo=photo, caption=text, reply_markup=reply_markup)
        else:
            await bot.send_message(chat_id=chat_id, text=text, reply_markup=reply_markup)
        return True
    except TelegramForbiddenError:
        logger.warning("المستخدم %s قافل البوت", chat_id)
        return False
    except TelegramAPIError as exc:
        logger.warning("فشل إرسال لـ %s: %s", chat_id, exc)
        return False
    except Exception:  # noqa: BLE001
        logger.exception("فشل إرسال غير متوقع لـ %s", chat_id)
        return False


async def notify_admins(
    bot: Bot,
    cfg: Config,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    photo: str | None = None,
) -> int:
    """بيبعت الطلب لشات الأدمن وللجروب (لو متظبطين)."""
    sent = 0
    for chat_id in cfg.notification_chats:
        if await safe_send(bot, chat_id, text, reply_markup=reply_markup, photo=photo):
            sent += 1
    return sent


async def notify_admins_text_only(bot: Bot, cfg: Config, text: str) -> None:
    """تنبيه نصي للأدمن (زي تنبيه صورة مكررة) - من غير أزرار."""
    await notify_admins(bot, cfg, text)
