"""التحقق من المدخلات - كله server-side، مفيش ثقة في أي حاجة جاية من العميل."""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

ACCOUNT_MIN_LEN = 4
ACCOUNT_MAX_LEN = 25

_DIGITS = re.compile(r"^\d+$")
_AMOUNT = re.compile(r"^\d{1,7}(?:[.,]\d{1,2})?$")
_USERNAME = re.compile(r"^@?([A-Za-z0-9_]{4,32})$")


def normalize_digits(text: str | None) -> str:
    """بيحوّل الأرقام العربي/الفارسي لإنجليزي وبيشيل المسافات والشرطات."""
    if not text:
        return ""
    table = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
    cleaned = text.translate(table).strip()
    cleaned = cleaned.replace(" ", "").replace("-", "").replace("_", "")
    return cleaned


def is_valid_account(text: str | None) -> bool:
    value = normalize_digits(text)
    return bool(value) and _DIGITS.match(value) is not None and ACCOUNT_MIN_LEN <= len(value) <= ACCOUNT_MAX_LEN


def parse_amount(text: str | None) -> Decimal | None:
    """بيرجع المبلغ كـ Decimal أو None لو مش رقم مقبول."""
    value = normalize_digits(text)
    if not value:
        return None
    value = value.replace(",", ".")
    if not _AMOUNT.match(value):
        return None
    try:
        amount = Decimal(value)
    except InvalidOperation:
        return None
    if amount <= 0:
        return None
    return amount.quantize(Decimal("0.01"))


def parse_number(text: str | None) -> Decimal | None:
    """للأرقام اللي الأدمن بيدخلها (رسوم/بونص) - بتقبل صفر."""
    value = normalize_digits(text).replace(",", ".")
    if not value:
        return None
    try:
        number = Decimal(value)
    except InvalidOperation:
        return None
    if number < 0 or number > Decimal("1000000"):
        return None
    return number


def parse_int(text: str | None, minimum: int = 1, maximum: int = 100000) -> int | None:
    value = normalize_digits(text)
    if not value or not _DIGITS.match(value):
        return None
    try:
        number = int(value)
    except ValueError:
        return None
    if minimum <= number <= maximum:
        return number
    return None


def normalize_username(text: str | None) -> str | None:
    """@User / user / https://t.me/user  ->  user"""
    if not text:
        return None
    value = text.strip()
    if "t.me/" in value:
        value = value.split("t.me/")[-1].strip("/")
    match = _USERNAME.match(value)
    return match.group(1) if match else None


def in_range(amount: Decimal, minimum: Decimal, maximum: Decimal) -> bool:
    return minimum <= amount <= maximum
