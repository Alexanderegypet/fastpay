"""نسخ احتياطي تلقائي لقاعدة SQLite + تنظيف النسخ القديمة."""
from __future__ import annotations

import asyncio
import logging
import sqlite3
from pathlib import Path

from app.config import BACKUP_DIR
from app.database.core import Database
from app.utils.clock import now_utc

logger = logging.getLogger(__name__)


def _prune(keep: int) -> None:
    backups = sorted(BACKUP_DIR.glob("fastpay-*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in backups[keep:]:
        try:
            old.unlink()
        except OSError:  # pragma: no cover
            logger.warning("مقدرتش أمسح النسخة القديمة %s", old)


def _copy_database(source: Path, target: Path) -> None:
    """نسخة متسقة باستخدام sqlite backup API من اتصال قراءة منفصل."""
    src = sqlite3.connect(f"file:{source}?mode=ro", uri=True)
    try:
        dst = sqlite3.connect(target)
        try:
            with dst:
                src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()


async def backup_now(db: Database, keep: int = 14) -> Path | None:
    if db.is_postgres:
        logger.info("النسخ الاحتياطي التلقائي هنا لـ SQLite بس - استخدم pg_dump لـ PostgreSQL")
        return None

    source = db.sqlite_path
    if source is None or not source.exists():
        return None

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = now_utc().strftime("%Y%m%d-%H%M%S")
    target_path = BACKUP_DIR / f"fastpay-{stamp}.db"

    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, _copy_database, source, target_path)
    _prune(keep)
    logger.info("نسخة احتياطية: %s", target_path)
    return target_path
