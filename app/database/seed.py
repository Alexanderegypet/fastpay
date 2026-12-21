"""أول تشغيل: تعبئة القيم الافتراضية (إعدادات، منصات، طرق دفع، أرقام استقبال، أدمن)."""
from __future__ import annotations

import logging

from app.config import Config, SETTING_DEFAULTS
from app.database.core import Database
from app.utils.clock import to_iso

logger = logging.getLogger(__name__)

DEFAULT_PLATFORMS: tuple[tuple[str, str, str], ...] = (
    ("فودافون كاش", "Vodafone Cash", "🔴"),
    ("اتصالات كاش", "Etisalat Cash", "🟢"),
    ("أورنج كاش", "Orange Cash", "🟠"),
    ("وي كاش", "WE Pay", "🟣"),
    ("إنستاباي", "InstaPay", "🏦"),
    ("فوري", "Fawry", "🟡"),
    ("ببجي موبايل", "PUBG Mobile", "🎮"),
    ("فري فاير", "Free Fire", "🔥"),
    ("بلايستيشن", "PlayStation", "🎮"),
    ("ستيم", "Steam", "💠"),
    ("جوجل بلاي", "Google Play", "▶️"),
    ("بينانس", "Binance", "🪙"),
)

DEFAULT_METHODS: tuple[tuple[str, str, str], ...] = (
    ("vodafone_cash", "فودافون كاش", "Vodafone Cash"),
    ("instapay", "إنستاباي", "InstaPay"),
)

# أرقام استقبال مؤقتة - الأدمن يغيّرها من اللوحة (placeholders)
DEFAULT_ACCOUNTS: tuple[tuple[str, str, str], ...] = (
    ("vodafone_cash", "01000000000", "اسم صاحب الحساب - عدّله من اللوحة"),
    ("instapay", "fastpay@instapay", "اسم صاحب الحساب - عدّله من اللوحة"),
)

DEFAULT_CANNED: tuple[str, ...] = (
    "تم استلام طلبك وهنراجعه حالًا ⏳",
    "الصورة مش واضحة، ابعت صورة تانية من فضلك 📸",
    "تم تنفيذ الطلب، شكرًا ليك ⚡",
)


async def seed(db: Database, cfg: Config) -> None:
    now = to_iso()

    for key, value in SETTING_DEFAULTS.items():
        await db.execute(
            "INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?) ON CONFLICT (key) DO NOTHING",
            (key, value, now),
        )

    platform_count = await db.fetchval("SELECT COUNT(*) FROM platforms") or 0
    if not platform_count:
        for order, (name_ar, name_en, emoji) in enumerate(DEFAULT_PLATFORMS, start=1):
            await db.execute(
                "INSERT INTO platforms (name_ar, name_en, emoji, is_active, sort_order, created_at) "
                "VALUES (?, ?, ?, 1, ?, ?)",
                (name_ar, name_en, emoji, order * 10, now),
            )

    method_count = await db.fetchval("SELECT COUNT(*) FROM payment_methods") or 0
    if not method_count:
        for order, (code, name_ar, name_en) in enumerate(DEFAULT_METHODS, start=1):
            await db.execute(
                "INSERT INTO payment_methods (code, name_ar, name_en, is_active, sort_order) "
                "VALUES (?, ?, ?, 1, ?)",
                (code, name_ar, name_en, order * 10),
            )

    account_count = await db.fetchval("SELECT COUNT(*) FROM receiving_accounts") or 0
    if not account_count:
        for code, number, holder in DEFAULT_ACCOUNTS:
            await db.execute(
                "INSERT INTO receiving_accounts (method_code, account_number, holder_name, is_active, created_at) "
                "VALUES (?, ?, ?, 1, ?)",
                (code, number, holder, now),
            )

    canned_count = await db.fetchval("SELECT COUNT(*) FROM canned_replies") or 0
    if not canned_count:
        for body in DEFAULT_CANNED:
            await db.execute("INSERT INTO canned_replies (body, created_at) VALUES (?, ?)", (body, now))

    for admin_id in cfg.admin_ids:
        await db.execute(
            "INSERT INTO admins (tg_id, name, added_at) VALUES (?, ?, ?) ON CONFLICT (tg_id) DO NOTHING",
            (admin_id, "owner", now),
        )

    logger.info("التعبئة الأولية خلصت (ADMIN_IDS: %s)", ", ".join(str(a) for a in cfg.admin_ids) or "لا شيء")
