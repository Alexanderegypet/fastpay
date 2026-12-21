"""طبقة الترجمة: كل نص في البوت بيتجاب من هنا.

- النصوص الأساسية في texts_ar.py / texts_en.py
- الأدمن يقدر يعمل override لأي مفتاح من لوحة التحكم (بيتخزن في قاعدة البيانات
  تحت اسم  i18n.<key>.<lang>  وبيتحمّل في _overrides).
"""
from __future__ import annotations

import html
from typing import Any

from .texts_ar import AR
from .texts_en import EN

LANGS: tuple[str, ...] = ("ar", "en")
DEFAULT_LANG = "ar"

TEXTS: dict[str, dict[str, str]] = {
    key: {"ar": ar_value, "en": EN.get(key, ar_value)} for key, ar_value in AR.items()
}

_overrides: dict[str, str] = {}


def set_overrides(values: dict[str, str]) -> None:
    """بيتنادى بعد تحميل الإعدادات من قاعدة البيانات."""
    global _overrides
    _overrides = {k: v for k, v in values.items() if k.startswith("i18n.") and v}


def norm_lang(code: str | None) -> str:
    if not code:
        return DEFAULT_LANG
    code = code.lower()
    return "ar" if code.startswith("ar") else "en" if code.startswith("en") else DEFAULT_LANG


def lang_from_telegram(code: str | None) -> str:
    """لغة أول مرة: عربي لو التليجرام عربي، وغير كده الافتراضي."""
    if code and code.lower().startswith("ar"):
        return "ar"
    return DEFAULT_LANG


def t(lang: str, key: str, **kwargs: Any) -> str:
    lang = lang if lang in LANGS else DEFAULT_LANG
    override = _overrides.get(f"i18n.{key}.{lang}")
    entry = TEXTS.get(key)
    if override:
        template = override
    elif entry is None:
        template = key
    else:
        template = entry.get(lang) or entry.get(DEFAULT_LANG) or key
    if kwargs:
        try:
            return template.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            return template
    return template


class Tr:
    """كائن صغير بيتنده زي الدالة: tr("btn_topup")"""

    __slots__ = ("lang",)

    def __init__(self, lang: str) -> None:
        self.lang = lang if lang in LANGS else DEFAULT_LANG

    def __call__(self, key: str, **kwargs: Any) -> str:
        return t(self.lang, key, **kwargs)


def for_lang(lang: str) -> Tr:
    return Tr(lang)


def esc(value: Any) -> str:
    """تنضيف أي نص جاي من المستخدم قبل ما يتحط في رسالة HTML."""
    return html.escape(str(value), quote=False)


def audit() -> list[str]:
    """مفاتيح ناقصة بين العربي والإنجليزي - بيستخدمه اختبار الـ smoke."""
    ar_keys, en_keys = set(AR), set(EN)
    return sorted(ar_keys ^ en_keys)
