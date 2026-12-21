"""قراءة/كتابة الإعدادات اللي الأدمن بيغيّرها من البوت (بكاش في الميموري)."""
from __future__ import annotations

from decimal import Decimal

from app.config import SETTING_DEFAULTS
from app.database.core import Database
from app.utils import i18n
from app.utils.clock import to_iso


class Settings:
    def __init__(self, db: Database) -> None:
        self.db = db
        self._cache: dict[str, str] = {}

    async def load(self) -> None:
        rows = await self.db.fetchall("SELECT key, value FROM settings")
        cache = {row["key"]: row["value"] for row in rows}
        for key, default in SETTING_DEFAULTS.items():
            cache.setdefault(key, default)
        self._cache = cache
        i18n.set_overrides(cache)

    # ------------------------------------------------------------------ reads
    def raw(self, key: str, default: str = "") -> str:
        value = self._cache.get(key)
        if value is None or value == "":
            return SETTING_DEFAULTS.get(key, default)
        return value

    def get_int(self, key: str, default: int = 0) -> int:
        try:
            return int(float(self.raw(key, str(default))))
        except (TypeError, ValueError):
            return default

    def get_float(self, key: str, default: str = "0") -> Decimal:
        try:
            return Decimal(str(self.raw(key, default)))
        except Exception:  # noqa: BLE001
            return Decimal(default)

    def get_str(self, key: str, default: str = "") -> str:
        return self.raw(key, default)

    def content(self, name: str, lang: str) -> str:
        """نص قابل للتعديل من الأدمن: content.<name>.<lang>"""
        for key in (f"content.{name}.{lang}", f"content.{name}.ar", f"content.{name}"):
            value = self._cache.get(key)
            if value:
                return value
        return SETTING_DEFAULTS.get(f"content.{name}", "")

    def as_dict(self) -> dict[str, str]:
        return dict(self._cache)

    # ----------------------------------------------------------------- writes
    async def set(self, key: str, value: str) -> None:
        await self.db.execute(
            "INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT (key) DO UPDATE SET value = ?, updated_at = ?",
            (key, value, to_iso(), value, to_iso()),
        )
        self._cache[key] = value
        if key.startswith("i18n."):
            i18n.set_overrides(self._cache)

    async def set_content(self, name: str, lang: str, value: str) -> None:
        await self.set(f"content.{name}.{lang}", value)
