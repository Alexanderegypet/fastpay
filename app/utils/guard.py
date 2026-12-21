"""Middlewares: تجهيز البيانات لكل handler + منع المحظورين + التأكد إن الأدمن أدمن فعلًا."""
from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message, TelegramObject

from app.config import Config
from app.database.core import Database
from app.database.repo import Repo
from app.database.settings import Settings
from app.utils.i18n import for_lang


class ContextMiddleware(BaseMiddleware):
    """بيحط db/repo/cfg/settings/المستخدم/اللغة في data لكل update."""

    def __init__(self, db: Database, repo: Repo, cfg: Config, settings: Settings) -> None:
        self.db = db
        self.repo = repo
        self.cfg = cfg
        self.settings = settings

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        data["db"] = self.db
        data["repo"] = self.repo
        data["cfg"] = self.cfg
        data["settings"] = self.settings

        tg_user = data.get("event_from_user")
        if tg_user is not None:
            row, is_new = await self.repo.user_touch(
                tg_user.id, tg_user.username, tg_user.first_name, self.cfg.default_lang
            )
            data["user"] = row
            data["is_new_user"] = is_new
            data["lang"] = (row or {}).get("lang") or self.cfg.default_lang
            data["is_admin"] = await self.repo.is_admin(tg_user.id)
        else:
            data.setdefault("user", None)
            data.setdefault("lang", self.cfg.default_lang)
            data.setdefault("is_admin", False)

        data["tr"] = for_lang(data["lang"])
        return await handler(event, data)


class BanGuard(BaseMiddleware):
    """أي عميل محظور بيتوقف هنا (الأدمن مستثنى)."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("user") or {}
        if user.get("is_banned") and not data.get("is_admin"):
            tr = data["tr"]
            settings: Settings = data["settings"]
            text = tr("banned_msg", support=settings.get_str("support_contact", "@FastPaySupport"))
            if isinstance(event, CallbackQuery):
                await event.answer(text[:190], show_alert=True)
            elif isinstance(event, Message):
                await event.answer(text)
            return None
        return await handler(event, data)


class IsAdmin(BaseFilter):
    """فلتر بيتأكد من قاعدة البيانات إن اللي بيكلم البوت أدمن."""

    async def __call__(self, event: TelegramObject, **data: Any) -> bool:
        return bool(data.get("is_admin"))


class NotBanned(BaseFilter):
    async def __call__(self, event: TelegramObject, **data: Any) -> bool:
        user = data.get("user") or {}
        return not user.get("is_banned")
