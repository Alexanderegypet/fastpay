"""تصدير الطلبات CSV / Excel."""
from __future__ import annotations

import csv
import io
from typing import Any, Iterable

HEADERS = [
    "رقم الطلب",
    "النوع",
    "الحالة",
    "آي دي العميل",
    "اليوزر",
    "المنصة",
    "الحساب",
    "المبلغ",
    "الرسوم",
    "الإجمالي",
    "الصافي",
    "طريقة الدفع",
    "التاريخ",
    "بواسطة",
    "سبب الرفض",
]

KIND_AR = {"topup": "شحن", "withdraw": "سحب"}
STATUS_AR = {
    "awaiting_payment": "بانتظار الدفع",
    "pending": "قيد المراجعة",
    "done": "تم التنفيذ",
    "rejected": "مرفوض",
    "expired": "منتهي المهلة",
}


def _rows(requests: Iterable[dict[str, Any]], usernames: dict[int, str]) -> list[list[Any]]:
    out: list[list[Any]] = []
    for request in requests:
        out.append(
            [
                request.get("ref", ""),
                KIND_AR.get(request.get("kind", ""), request.get("kind", "")),
                STATUS_AR.get(request.get("status", ""), request.get("status", "")),
                request.get("user_id", ""),
                usernames.get(int(request.get("user_id") or 0), ""),
                request.get("platform_name") or "",
                request.get("account") or "",
                request.get("amount") or "",
                request.get("fee") or "",
                request.get("total") or "",
                request.get("net") or "",
                request.get("method_name") or "",
                (request.get("created_at") or "").replace("T", " "),
                request.get("reviewed_by") or "",
                request.get("reject_reason") or "",
            ]
        )
    return out


def build_csv(requests: list[dict[str, Any]], usernames: dict[int, str]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(HEADERS)
    writer.writerows(_rows(requests, usernames))
    return ("\ufeff" + buffer.getvalue()).encode("utf-8")


def build_xlsx(requests: list[dict[str, Any]], usernames: dict[int, str]) -> bytes | None:
    try:
        from openpyxl import Workbook
    except ImportError:  # لو المكتبة مش متسطبة نرجع CSV
        return None

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "الطلبات"
    sheet.append(HEADERS)
    for row in _rows(requests, usernames):
        sheet.append(row)
    sheet.freeze_panes = "A2"
    for column in sheet.columns:
        width = max(len(str(cell.value or "")) for cell in column) + 2
        sheet.column_dimensions[column[0].column_letter].width = min(width, 40)

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
