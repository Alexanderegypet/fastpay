"""تجميع البوت: البوت، الديسباتشر، الـ middlewares، الراوترز، والتشغيل (webhook أو polling)."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import ErrorEvent

from app.admin import router as admin_router
from app.config import Config, ensure_dirs
from app.database.backup import backup_now
from app.database.core import Database
from app.database.repo import Repo
from app.database.seed import seed
from app.database.settings import Settings
from app.handlers import common, fallback, info, orders, referral, support, topup, withdraw
from app.services.sweeper import backup_loop, expire_loop
from app.utils.guard import BanGuard, ContextMiddleware
from app.utils.i18n import for_lang
from app.utils.notify import safe_send

logger = logging.getLogger(__name__)


def create_bot(cfg: Config) -> Bot:
    return Bot(token=cfg.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))


class App:
    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.db = Database(cfg.database_url)
        self.repo = Repo(self.db)
        self.settings = Settings(self.db)
        self.bot: Bot | None = None
        self.dp: Dispatcher | None = None
        self._tasks: list[asyncio.Task[Any]] = []

    # ------------------------------------------------------------------ setup
    async def setup(self, strict: bool = True) -> None:
        if strict:
            self.cfg.validate()
        ensure_dirs()
        await self.db.connect()
        await self.db.init_schema()
        await seed(self.db, self.cfg)
        await self.settings.load()
        self.bot = create_bot(self.cfg)
        self.dp = self._build_dispatcher()

        path = await backup_now(self.db, keep=self.cfg.backup_keep)
        if path:
            logger.info("نسخة احتياطية عند التشغيل: %s", path)

        self._tasks = [
            asyncio.create_task(expire_loop(self.bot, self.repo), name="expire-loop"),
            asyncio.create_task(backup_loop(self.db, self.cfg), name="backup-loop"),
        ]
        logger.info("البوت جاهز (%s)", self.cfg.run_mode)

    def _build_dispatcher(self) -> Dispatcher:
        assert self.bot is not None
        dp = Dispatcher(storage=MemoryStorage())

        context = ContextMiddleware(self.db, self.repo, self.cfg, self.settings)
        dp.message.outer_middleware(context)
        dp.callback_query.outer_middleware(context)

        ban = BanGuard()
        dp.message.middleware(ban)
        dp.callback_query.middleware(ban)

        # الأدمن الأول، وبعده مسارات العميل، والـ fallback آخر واحد
        dp.include_router(admin_router)
        dp.include_router(common.router)
        dp.include_router(topup.router)
        dp.include_router(withdraw.router)
        dp.include_router(orders.router)
        dp.include_router(info.router)
        dp.include_router(referral.router)
        dp.include_router(support.router)
        dp.include_router(fallback.router)

        settings = self.settings

        async def on_error(event: ErrorEvent) -> bool:
            logger.exception("خطأ غير متوقع", exc_info=event.exception)
            update = event.update
            support_contact = settings.get_str("support_contact", "@FastPaySupport")
            if update.callback_query is not None:
                callback = update.callback_query
                lang = "ar"
                row = await self.repo.user_get(callback.from_user.id)
                if row:
                    lang = row.get("lang") or "ar"
                tr = for_lang(lang)
                try:
                    await callback.answer("⚠️", show_alert=False)
                except Exception:  # noqa: BLE001
                    pass
                if callback.message:
                    await safe_send(
                        self.bot,  # type: ignore[arg-type]
                        callback.message.chat.id,
                        tr("error_generic", support=support_contact),
                    )
                return True
            if update.message is not None:
                message = update.message
                row = await self.repo.user_get(message.from_user.id) if message.from_user else None
                tr = for_lang((row or {}).get("lang") or "ar")
                await safe_send(
                    self.bot,  # type: ignore[arg-type]
                    message.chat.id,
                    tr("error_generic", support=support_contact),
                )
                return True
            return True

        dp.errors.register(on_error)
        return dp

    # --------------------------------------------------------------- shutdown
    async def shutdown(self) -> None:
        for task in self._tasks:
            task.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks = []
        if self.bot is not None:
            await self.bot.session.close()
        await self.db.close()
        logger.info("تم الإغلاق")

    # ------------------------------------------------------------------- run
    async def run(self) -> None:
        await self.setup(strict=True)
        assert self.bot is not None and self.dp is not None
        try:
            if self.cfg.run_mode == "webhook":
                await self._run_webhook()
            else:
                await self._run_polling()
        finally:
            await self.shutdown()

    async def _run_polling(self) -> None:
        assert self.bot is not None and self.dp is not None
        # من غير ما نرمي الرسايل اللي وصلت والبوت واقف: العميل مش مسؤول عن downtime
        await self.bot.delete_webhook(drop_pending_updates=False)
        logger.info("شغال في وضع polling... (Ctrl+C للإيقاف)")
        await self.dp.start_polling(
            self.bot,
            allowed_updates=self.dp.resolve_used_update_types(),
            handle_signals=True,
        )

    async def _run_webhook(self) -> None:
        from aiohttp import web
        from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

        assert self.bot is not None and self.dp is not None
        cfg = self.cfg
        secret = cfg.webhook_secret
        if not all(char.isalnum() or char in "_-" for char in secret):
            raise RuntimeError("WEBHOOK_SECRET لازم حروف وأرقام و _ و - بس")

        app = web.Application()

        async def healthz(_: web.Request) -> web.Response:
            return web.Response(text="ok")

        app.router.add_get("/healthz", healthz)
        SimpleRequestHandler(dispatcher=self.dp, bot=self.bot, secret_token=secret).register(
            app, path=cfg.webhook_path
        )
        setup_application(app, self.dp, bot=self.bot)

        await self.bot.set_webhook(
            cfg.webhook_url,
            secret_token=secret,
            drop_pending_updates=False,
            allowed_updates=self.dp.resolve_used_update_types(),
        )
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, cfg.host, cfg.port)
        await site.start()
        logger.info("الويبهوك شغال على %s (المنفذ %s)", cfg.webhook_url, cfg.port)
        try:
            await asyncio.Event().wait()
        finally:
            await runner.cleanup()
