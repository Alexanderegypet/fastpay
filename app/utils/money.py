"""حسابات الفلوس - كل الأرقام بتتحسب بـ Decimal على السيرفر."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

TWO = Decimal("0.01")
CENT = Decimal("0.01")


def d(value: object, default: str = "0") -> Decimal:
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value))
    except Exception:  # noqa: BLE001 - أي قيمة غريبة تبقى صفر
        return Decimal(default)


def money(value: Decimal | float | str) -> Decimal:
    return d(value).quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class Quote:
    """نتيجة حساب الطلب: المبلغ، الرسوم، البونص، الإجمالي اللي يدفعه، والصافي اللي يستلمه."""

    amount: Decimal
    fee: Decimal
    bonus: Decimal
    total: Decimal  # اللي العميل بيدفعه (شحن)
    net: Decimal  # اللي العميل بيستلمه (سحب)
    credited: Decimal  # اللي بيتضاف لرصيده بعد الشحن

    @property
    def fee_percent_effective(self) -> Decimal:
        if self.amount <= 0:
            return Decimal("0")
        return ((self.fee / self.amount) * 100).quantize(TWO)


def quote_topup(amount: Decimal, fee_percent: Decimal, fee_fixed: Decimal, bonus_percent: Decimal) -> Quote:
    fee = money(amount * d(fee_percent) / 100 + d(fee_fixed))
    bonus = money(amount * d(bonus_percent) / 100)
    total = money(amount + fee)
    credited = money(amount + bonus)
    return Quote(amount=money(amount), fee=fee, bonus=bonus, total=total, net=credited, credited=credited)


def quote_withdraw(amount: Decimal, fee_percent: Decimal, fee_fixed: Decimal) -> Quote:
    fee = money(amount * d(fee_percent) / 100 + d(fee_fixed))
    net = money(amount - fee)
    return Quote(amount=money(amount), fee=fee, bonus=Decimal("0"), total=money(amount), net=net, credited=Decimal("0"))


def fmt_money(value: Decimal | float | str, lang: str = "ar") -> str:
    amount = money(value)
    text = f"{amount:,.2f}".rstrip("0").rstrip(".")
    return f"{text} ج.م" if lang == "ar" else f"EGP {text}"


def fmt_percent(value: Decimal | float | str) -> str:
    number = d(value).quantize(TWO)
    text = f"{number:,.2f}".rstrip("0").rstrip(".")
    return f"{text}%"


def fmt_dt(value: datetime | None, tz_name: str = "Africa/Cairo", lang: str = "ar") -> str:
    if value is None:
        return "-"
    try:
        from zoneinfo import ZoneInfo

        local = value.astimezone(ZoneInfo(tz_name))
    except Exception:  # noqa: BLE001
        local = value
    return local.strftime("%Y-%m-%d %H:%M")


def fmt_time(value: datetime | None, tz_name: str = "Africa/Cairo") -> str:
    if value is None:
        return "-"
    try:
        from zoneinfo import ZoneInfo

        local = value.astimezone(ZoneInfo(tz_name))
    except Exception:  # noqa: BLE001
        local = value
    return local.strftime("%H:%M")
