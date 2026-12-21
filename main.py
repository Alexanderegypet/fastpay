"""نقطة تشغيل البوت.

    python main.py            # يشغل البوت (polling أو webhook حسب .env)
    python main.py --check    # يتأكد إن كل حاجة متظبطة من غير ما يتصل بتليجرام
"""
from __future__ import annotations

import asyncio
import logging
import sys

from app.bot import App
from app.config import ConfigError, load_config


def setup_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)


async def check() -> int:
    """فحص سريع: الإعدادات، قاعدة البيانات، والجداول، والراوترز."""
    cfg = load_config()
    app = App(cfg)
    problems: list[str] = []
    try:
        cfg.validate()
    except ConfigError as exc:
        problems.append(str(exc))

    await app.setup(strict=False)
    try:
        platforms = await app.repo.platforms(active_only=False)
        methods = await app.repo.methods(active_only=False)
        accounts = await app.repo.accounts_all()
        admins = await app.repo.admin_ids()
        print("✅ قاعدة البيانات اشتغلت:", app.db.dialect, app.db.sqlite_path or "(postgres)")
        print(f"✅ المنصات: {len(platforms)} | طرق الدفع: {len(methods)} | أرقام الاستقبال: {len(accounts)}")
        print(f"✅ الأدمن: {admins or 'لسه مفيش - ظبط ADMIN_IDS في .env'}")
        print(f"✅ الراوترز: {len(app.dp.sub_routers) if app.dp else 0} | وضع التشغيل: {cfg.run_mode}")
        print(f"✅ الإشعارات هتتبعت لـ: {cfg.notification_chats}")
        if problems:
            print("\n⚠️ محتاج تظبط الحاجات دي قبل التشغيل:")
            for problem in problems:
                print(problem)
            return 1
        print("\n🎉 كل حاجة تمام. شغّل البوت بـ:  python main.py")
        return 0
    finally:
        await app.shutdown()


def main() -> int:
    setup_logging("INFO")
    if "--check" in sys.argv:
        return asyncio.run(check())

    cfg = load_config()
    setup_logging(cfg.log_level)
    app = App(cfg)
    try:
        asyncio.run(app.run())
    except ConfigError as exc:
        print("\n❌ مشاكل في الإعدادات:\n")
        print(str(exc))
        print("\nافتح ملف .env وظبط القيم دي، أو راجع README.md")
        return 1
    except KeyboardInterrupt:
        print("\nتم الإيقاف.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
