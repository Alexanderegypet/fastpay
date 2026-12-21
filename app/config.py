"""
كل الـ placeholders والثوابت في الملف ده (أو في ملف .env).

- اللي في .env: التوكن، آي دي الأدمن، قاعدة البيانات، إعدادات الـ webhook.
- اللي تحت في SETTING_DEFS: القيم اللي الأدمن يقدر يغيّرها من البوت نفسه
  (الحدود، الرسوم، البونص، النصوص، أرقام الاستقبال... وكلها محفوظة في قاعدة البيانات).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
BACKUP_DIR = BASE_DIR / "backups"
EXPORT_DIR = BASE_DIR / "exports"

load_dotenv(BASE_DIR / ".env")


def _str(name: str, default: str = "") -> str:
    value = os.getenv(name)
    return default if value is None else value.strip()


def _int(name: str, default: int) -> int:
    raw = _str(name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:  # pragma: no cover - config error path
        raise ValueError(f"{name} لازم يكون رقم صحيح، القيمة الحالية: {raw!r}") from exc


def _id_list(name: str) -> tuple[int, ...]:
    out: list[int] = []
    for chunk in _str(name).replace(";", ",").split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        try:
            out.append(int(chunk))
        except ValueError as exc:
            raise ValueError(f"{name} فيه قيمة مش رقم: {chunk!r}") from exc
    return tuple(out)


def _optional_id(name: str) -> int | None:
    raw = _str(name)
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} لازم يكون آي دي رقمي، القيمة الحالية: {raw!r}") from exc


class ConfigError(RuntimeError):
    """خطأ في الإعدادات - البوت بيقف ويطبع رسالة واضحة."""


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_ids: tuple[int, ...]
    admin_chat_id: int | None
    admin_group_id: int | None
    database_url: str
    run_mode: str
    webhook_base: str
    webhook_path: str
    webhook_secret: str
    host: str
    port: int
    timezone: str
    default_lang: str
    max_upload_mb: int
    backup_interval_hours: int
    backup_keep: int
    log_level: str

    @property
    def webhook_url(self) -> str:
        if not self.webhook_base:
            return ""
        return f"{self.webhook_base.rstrip('/')}{self.webhook_path}"

    @property
    def notification_chats(self) -> list[int]:
        """الأماكن اللي بتوصلها الطلبات: شات الأدمن + جروب الأدمن."""
        chats: list[int] = []
        if self.admin_chat_id:
            chats.append(self.admin_chat_id)
        elif self.admin_ids:
            chats.append(self.admin_ids[0])
        if self.admin_group_id:
            chats.append(self.admin_group_id)
        return chats

    def validate(self) -> None:
        problems: list[str] = []
        if not self.bot_token or ":" not in self.bot_token or "ReplaceMe" in self.bot_token:
            problems.append(
                "BOT_TOKEN ناقص أو غلط. هاته من @BotFather وحطه في ملف .env "
                "(شكله: 123456789:AA...)"
            )
        if not self.admin_ids:
            problems.append(
                "ADMIN_IDS فاضي. حط الآي دي بتاعك على تليجرام في .env "
                "(تعرفه من @userinfobot). من غير كده مش هتقدر تدخل /admin."
            )
        if self.run_mode not in {"polling", "webhook"}:
            problems.append("RUN_MODE لازم يكون polling أو webhook.")
        if self.run_mode == "webhook":
            if not self.webhook_base.startswith("https://"):
                problems.append("في وضع webhook لازم WEBHOOK_BASE يبدأ بـ https://")
            if len(self.webhook_secret) < 16:
                problems.append("WEBHOOK_SECRET لازم 16 حرف على الأقل (أمان للويبهوك).")
        if problems:
            raise ConfigError("\n".join(["مشاكل في الإعدادات:", *[f" - {p}" for p in problems]]))


def load_config() -> Config:
    cfg = Config(
        bot_token=_str("BOT_TOKEN"),
        admin_ids=_id_list("ADMIN_IDS"),
        admin_chat_id=_optional_id("ADMIN_CHAT_ID"),
        admin_group_id=_optional_id("ADMIN_GROUP_ID"),
        database_url=_str("DATABASE_URL", "sqlite:///data/fastpay.db"),
        run_mode=_str("RUN_MODE", "polling").lower(),
        webhook_base=_str("WEBHOOK_BASE"),
        webhook_path=_str("WEBHOOK_PATH", "/webhook"),
        webhook_secret=_str("WEBHOOK_SECRET"),
        host=_str("HOST", "0.0.0.0"),
        port=_int("PORT", 8080),
        timezone=_str("TZ", "Africa/Cairo"),
        default_lang=_str("DEFAULT_LANG", "ar") or "ar",
        max_upload_mb=_int("MAX_UPLOAD_MB", 8),
        backup_interval_hours=_int("BACKUP_INTERVAL_HOURS", 6),
        backup_keep=_int("BACKUP_KEEP", 14),
        log_level=_str("LOG_LEVEL", "INFO").upper(),
    )
    return cfg


# ---------------------------------------------------------------------------
# الإعدادات اللي بتتخزن في قاعدة البيانات ويقدر الأدمن يغيّرها من /admin
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class SettingDef:
    key: str
    default: str
    kind: str  # int | float | text | bool
    ar: str
    en: str
    group: str  # limits | fees | content | links


SETTING_DEFS: tuple[SettingDef, ...] = (
    # --- الحدود ---
    SettingDef("min_topup", "50", "float", "أقل مبلغ شحن (ج.م)", "Min top-up (EGP)", "limits"),
    SettingDef("max_topup", "20000", "float", "أكبر مبلغ شحن (ج.م)", "Max top-up (EGP)", "limits"),
    SettingDef("min_withdraw", "100", "float", "أقل مبلغ سحب (ج.م)", "Min withdrawal (EGP)", "limits"),
    SettingDef("max_withdraw", "15000", "float", "أكبر مبلغ سحب (ج.م)", "Max withdrawal (EGP)", "limits"),
    SettingDef(
        "max_pending_requests", "3", "int",
        "أقصى عدد طلبات مفتوحة للعميل", "Max open requests per customer", "limits",
    ),
    SettingDef(
        "payment_window_minutes", "15", "int",
        "مهلة الدفع بالدقايق", "Payment window (minutes)", "limits",
    ),
    # --- الرسوم والبونص ---
    SettingDef("fee_percent_topup", "0", "float", "رسوم الشحن %", "Top-up fee %", "fees"),
    SettingDef("fee_fixed_topup", "0", "float", "رسوم الشحن الثابتة (ج.م)", "Top-up fixed fee (EGP)", "fees"),
    SettingDef("bonus_percent_topup", "0", "float", "بونص الشحن %", "Top-up bonus %", "fees"),
    SettingDef("fee_percent_withdraw", "2", "float", "رسوم السحب %", "Withdrawal fee %", "fees"),
    SettingDef("fee_fixed_withdraw", "0", "float", "رسوم السحب الثابتة (ج.م)", "Withdrawal fixed fee (EGP)", "fees"),
    SettingDef(
        "referral_bonus", "25", "float",
        "مكافأة دعوة صديق (لكل طرف، ج.م)", "Referral bonus per side (EGP)", "fees",
    ),
    # --- لينكات وبيانات ---
    SettingDef("support_contact", "@FastPaySupport", "text", "يوزر الدعم الفني", "Support username", "links"),
    SettingDef("channel_url", "", "text", "لينك قناة التليجرام (اختياري)", "Telegram channel link", "links"),
    # --- نصوص يقدر الأدمن يعدلها ---
    SettingDef(
        "content.welcome", "", "text",
        "نص الترحيب (زيادة على رسالة /start)", "Welcome text (extra)", "content",
    ),
    SettingDef(
        "content.prices_note", "", "text",
        "ملاحظة تحت صفحة الأسعار", "Note under the prices page", "content",
    ),
    SettingDef(
        "content.offers",
        "مفيش عروض شغالة دلوقتي.\nتابعنا وأول ما ينزل عرض هتلاقيه هنا.",
        "text", "نص صفحة العروض", "Offers page text", "content",
    ),
    SettingDef(
        "content.faq",
        "س: الشحن بياخد وقت قد إيه؟\nج: من 5 لـ 30 دقيقة في أوقات العمل.\n\n"
        "س: لو بعت مبلغ غلط أعمل إيه؟\nج: كلم الدعم الفني فورًا وهنراجعه.\n\n"
        "س: السحب بيوصل إمتى؟\nج: بعد تأكيد الأدمن، عادة في نفس اليوم.",
        "text", "نص صفحة الأسئلة الشائعة", "FAQ page text", "content",
    ),
    SettingDef(
        "content.support_intro",
        "ابعت رسالتك هنا وهتوصل للدعم الفني، وهنرد عليك في نفس المحادثة.",
        "text", "مقدمة صفحة الدعم", "Support intro text", "content",
    ),
)

SETTING_DEFAULTS: dict[str, str] = {d.key: d.default for d in SETTING_DEFS}
SETTING_BY_KEY: dict[str, SettingDef] = {d.key: d for d in SETTING_DEFS}


def ensure_dirs() -> None:
    for path in (DATA_DIR, BACKUP_DIR, EXPORT_DIR):
        path.mkdir(parents=True, exist_ok=True)
