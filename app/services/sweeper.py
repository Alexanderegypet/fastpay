"""مهام الخلفية: إنهاء الطلبات اللي عدت مهلتها + نسخ احتياطي دوري."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot

from app.config import Config
from app.database.backup import backup_now
from app.database.core import Database
from app.database.repo import Repo
from app.utils.i18n import for_lang
from app.utils.notify import safe_send

logger = logging.getLogger(__name__)


async def expire_loop(bot: Bot, repo: Repo) -> None:
    """كل دقيقة: أي طلب شحن عدت مهلته يتحول لـ منتهي المهلة والعميل يتبلغ."""
    while True:
        try:
            expired = await repo.expire_overdue()
            for request in expired:
                customer = await repo.user_get(request["user_id"]) or {}
                tr = for_lang(customer.get("lang") or "ar")
                await safe_send(bot, request["user_id"], tr("tu_expired"))
                logger.info("طلب منتهي المهلة: %s", request["ref"])
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            logger.exception("خطأ في فحص الطلبات المنتهية")
        await asyncio.sleep(60)


async def backup_loop(db: Database, cfg: Config) -> None:
    """نسخة احتياطية كل BACKUP_INTERVAL_HOURS ساعة."""
    interval = max(cfg.backup_interval_hours, 1) * 3600
    while True:
        await asyncio.sleep(interval)
        try:
            await backup_now(db, keep=cfg.backup_keep)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            logger.exception("فشل النسخ الاحتياطي الدوري")
