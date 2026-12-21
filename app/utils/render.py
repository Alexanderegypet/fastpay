"""تجهيز نصوص الطلبات (كارت الأدمن + تفاصيل العميل) من صف قاعدة البيانات."""
from __future__ import annotations

from typing import Any

from app.utils.i18n import Tr, esc
from app.utils.money import fmt_dt, fmt_money

STATUS_KEY = {
    "awaiting_payment": "st_pending",
    "pending": "st_pending",
    "done": "st_done",
    "rejected": "st_rejected",
    "expired": "st_expired",
}


def status_label(tr: Tr, status: str) -> str:
    return tr(STATUS_KEY.get(status, "st_pending"))


def kind_label(tr: Tr, kind: str) -> str:
    return tr("kind_topup" if kind == "topup" else "kind_withdraw")


def admin_card(
    tr: Tr,
    request: dict[str, Any],
    customer: dict[str, Any] | None,
    duplicate_ref: str | None = None,
    tz: str = "Africa/Cairo",
) -> str:
    customer = customer or {}
    username = f"@{customer['username']}" if customer.get("username") else ""
    extra = ""
    if request["kind"] == "topup":
        extra = f"{tr('lbl_total')}: {fmt_money(request['total'], tr.lang)}\n"
        if request.get("bonus"):
            extra += f"{tr('lbl_bonus')}: {fmt_money(request['bonus'], tr.lang)}\n"
    else:
        extra = f"{tr('lbl_net')}: {fmt_money(request['net'], tr.lang)}\n"
    dup = tr("adm_dup_flag", ref=esc(duplicate_ref)) if duplicate_ref else ""
    return tr(
        "adm_req_card",
        kind=kind_label(tr, request["kind"]),
        status=status_label(tr, request["status"]),
        ref=esc(request["ref"]),
        name=esc(customer.get("first_name") or "-"),
        username=username,
        tg_id=request["user_id"],
        platform=esc(request.get("platform_name") or "-"),
        account=esc(request["account"]),
        amount=fmt_money(request["amount"], tr.lang),
        fee=fmt_money(request["fee"], tr.lang),
        extra=extra,
        method=esc(request.get("method_name") or "-"),
        date=fmt_dt(_as_dt(request.get("created_at")), tz, tr.lang),
        dup=dup,
    )


def customer_detail(tr: Tr, request: dict[str, Any], tz: str = "Africa/Cairo") -> str:
    extra = ""
    if request["kind"] == "topup":
        extra = f"{tr('lbl_total')}: {fmt_money(request['total'], tr.lang)}\n"
        if request.get("bonus"):
            extra += f"{tr('lbl_bonus')}: {fmt_money(request['bonus'], tr.lang)}\n"
    else:
        extra = f"{tr('lbl_net')}: {fmt_money(request['net'], tr.lang)}\n"
    if request.get("receive_account"):
        extra += f"{tr('lbl_account')}: <code>{esc(request['receive_account'])}</code>\n"
    reason = ""
    if request["status"] == "rejected" and request.get("reject_reason"):
        reason = f"{tr('lbl_reason')}: {esc(request['reject_reason'])}\n"
    return tr(
        "order_detail",
        ref=esc(request["ref"]),
        kind=kind_label(tr, request["kind"]),
        platform=esc(request.get("platform_name") or "-"),
        account=esc(request["account"]),
        amount=fmt_money(request["amount"], tr.lang),
        fee=fmt_money(request["fee"], tr.lang),
        extra=extra,
        status=status_label(tr, request["status"]),
        date=fmt_dt(_as_dt(request.get("created_at")), tz, tr.lang),
        reason=reason,
    )


def _as_dt(value: Any):
    from app.utils.clock import parse_iso

    if value is None:
        return None
    if hasattr(value, "astimezone"):
        return value
    return parse_iso(str(value))
