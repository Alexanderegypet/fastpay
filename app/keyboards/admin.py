"""أزرار لوحة الأدمن."""
from __future__ import annotations

from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.config import SETTING_DEFS, SettingDef
from app.keyboards.common import back_only, btn
from app.keyboards.user import STATUS_EMOJI, STATUS_KEYS, method_name, platform_name
from app.utils.i18n import Tr
from app.utils.money import fmt_money

REJECT_REASONS: tuple[tuple[str, str], ...] = (
    ("الصورة مش واضحة", "الصورة مش واضحة، ابعت صورة تانية للتحويل من فضلك."),
    ("المبلغ مش مطابق", "المبلغ اللي اتحول مش مطابق للمبلغ المطلوب."),
    ("التحويل مش واصل", "التحويل مش واصل على حسابنا لحد دلوقتي."),
    ("رقم الحساب غلط", "رقم الحساب اللي بعته مش صحيح، راجعه وابعت طلب جديد."),
    ("مخالف للشروط", "الطلب مخالف لشروط الخدمة."),
)


def admin_menu(tr: Tr, pending: int) -> InlineKeyboardMarkup:
    pending_label = tr("adm_btn_pending") + (f" ({pending})" if pending else "")
    rows = [
        [btn(pending_label, "adm:pending")],
        [btn(tr("adm_btn_stats"), "adm:stats"), btn(tr("adm_btn_export"), "adm:export")],
        [btn(tr("adm_btn_platforms"), "adm:plat"), btn(tr("adm_btn_accounts"), "adm:acc")],
        [btn(tr("adm_btn_settings"), "adm:set"), btn(tr("adm_btn_texts"), "adm:txt")],
        [btn(tr("adm_btn_search"), "adm:search"), btn(tr("adm_btn_ban"), "adm:ban")],
        [btn(tr("adm_btn_broadcast"), "adm:bcast"), btn(tr("adm_btn_canned"), "adm:canned")],
        [btn(tr("adm_btn_backup"), "adm:backup"), btn(tr("btn_main_menu"), "menu:main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def pending_list(tr: Tr, requests: list[dict[str, Any]]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for request in requests:
        kind_key = "kind_topup" if request["kind"] == "topup" else "kind_withdraw"
        emoji = STATUS_EMOJI.get(request["status"], "•")
        label = f"{emoji} {tr(kind_key)} • {fmt_money(request['amount'], tr.lang)} • {request['ref']}"
        rows.append([btn(label[:60], f"adm:req:{request['id']}")])
    rows.append([btn(tr("btn_back"), "adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def request_card(tr: Tr, request: dict[str, Any]) -> InlineKeyboardMarkup:
    rid = request["id"]
    rows: list[list[InlineKeyboardButton]] = []
    if request["kind"] == "topup":
        rows.append([btn(tr("adm_btn_confirm"), f"adm:req:{rid}:ok"), btn(tr("adm_btn_reject"), f"adm:req:{rid}:no")])
    else:
        rows.append([btn(tr("adm_btn_done"), f"adm:req:{rid}:ok"), btn(tr("adm_btn_reject"), f"adm:req:{rid}:no")])
    rows.append([btn(tr("adm_btn_msg"), f"adm:req:{rid}:msg")])
    rows.append([btn(tr("btn_back"), "adm:pending"), btn(tr("btn_main_menu"), "adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def reject_reasons(tr: Tr, request_id: int) -> InlineKeyboardMarkup:
    rows = [[btn(label, f"adm:reason:{request_id}:{index}")] for index, (label, _) in enumerate(REJECT_REASONS)]
    rows.append([btn(tr("btn_back"), f"adm:req:{request_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def platforms_list(tr: Tr, platforms: list[dict[str, Any]]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for platform in platforms:
        mark = "✅" if platform["is_active"] else "⛔"
        label = f"{mark} {platform.get('emoji') or '🔹'} {platform_name(platform, tr.lang)}"
        rows.append([btn(label[:60], f"adm:plat:{platform['id']}")])
    rows.append([btn(tr("adm_platform_add"), "adm:plat:add")])
    rows.append([btn(tr("btn_back"), "adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def accounts_list(
    tr: Tr, accounts: list[dict[str, Any]], methods: list[dict[str, Any]]
) -> InlineKeyboardMarkup:
    names = {method["code"]: method_name(method, tr.lang) for method in methods}
    rows: list[list[InlineKeyboardButton]] = []
    for account in accounts:
        label = f"{names.get(account['method_code'], account['method_code'])}: {account['account_number']} 🗑"
        rows.append([btn(label[:60], f"adm:acc:del:{account['id']}")])
    rows.append([btn(tr("adm_account_add"), "adm:acc:add"), btn("🏦 طرق الدفع" if tr.lang == "ar" else "🏦 Methods", "adm:methods")])
    rows.append([btn(tr("btn_back"), "adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def methods_pick(tr: Tr, methods: list[dict[str, Any]]) -> InlineKeyboardMarkup:
    rows = [[btn(method_name(method, tr.lang), f"adm:acc:m:{method['code']}")] for method in methods]
    rows.append([btn(tr("btn_back"), "adm:acc")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def methods_list(tr: Tr, methods: list[dict[str, Any]]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for method in methods:
        mark = "✅" if method["is_active"] else "⛔"
        rows.append([btn(f"{mark} {method_name(method, tr.lang)}"[:60], f"adm:method:{method['id']}")])
    rows.append([btn(tr("btn_back"), "adm:acc")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def settings_list(tr: Tr, values: dict[str, str], group: str = "limits") -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for definition in SETTING_DEFS:
        if definition.group != group:
            continue
        label = definition.ar if tr.lang == "ar" else definition.en
        current = values.get(definition.key, definition.default)
        rows.append([btn(f"{label}: {current}"[:60], f"adm:set:{definition.key}")])
    other = "fees" if group == "limits" else "limits"
    other_label = "💰 الرسوم والبونص" if other == "fees" else "📏 الحدود"
    if tr.lang == "en":
        other_label = "💰 Fees & bonus" if other == "fees" else "📏 Limits"
    rows.append([btn(other_label, f"adm:set:grp:{other}")])
    rows.append([btn(tr("btn_back"), "adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def texts_list(tr: Tr, definitions: list[SettingDef]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for definition in definitions:
        label = definition.ar if tr.lang == "ar" else definition.en
        rows.append([btn(label[:60], f"adm:txt:{definition.key}")])
    rows.append([btn("✏️ نص تاني بالكود" if tr.lang == "ar" else "✏️ Other text by key", "adm:txt:custom")])
    rows.append([btn(tr("btn_back"), "adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def canned_list(tr: Tr, items: list[dict[str, Any]]) -> InlineKeyboardMarkup:
    rows = [[btn(item["body"][:55], f"adm:canned:del:{item['id']}")] for item in items]
    rows.append([btn(tr("adm_canned_add"), "adm:canned:add")])
    rows.append([btn(tr("btn_back"), "adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def export_menu(tr: Tr) -> InlineKeyboardMarkup:
    rows = [
        [btn("📅 النهارده • CSV", "adm:exp:today:csv"), btn("📅 النهارده • Excel", "adm:exp:today:xlsx")],
        [btn("🗓 الشهر • CSV", "adm:exp:month:csv"), btn("🗓 الشهر • Excel", "adm:exp:month:xlsx")],
        [btn("📚 الكل • CSV", "adm:exp:all:csv"), btn("📚 الكل • Excel", "adm:exp:all:xlsx")],
        [btn(tr("btn_back"), "adm:menu")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def broadcast_segments(tr: Tr) -> InlineKeyboardMarkup:
    rows = [
        [btn(tr("adm_seg_all"), "adm:bcast:all")],
        [btn(tr("adm_seg_active"), "adm:bcast:active")],
        [btn(tr("adm_seg_pending"), "adm:bcast:pending")],
        [btn(tr("adm_seg_topup"), "adm:bcast:topup")],
        [btn(tr("btn_back"), "adm:menu")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def broadcast_confirm(tr: Tr) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [btn(tr("btn_confirm"), "adm:bcast:go")],
            [btn(tr("btn_cancel"), "adm:menu")],
        ]
    )


def customer_msg_kb(tr: Tr, user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [btn(tr("btn_cancel"), f"adm:user:{user_id}")],
        ]
    )


def canned_quick(tr: Tr, user_id: int, items: list[dict[str, Any]]) -> InlineKeyboardMarkup:
    """الردود الجاهزة كأزرار وقت الرد على عميل."""
    rows = [[btn(item["body"][:50], f"adm:csend:{user_id}:{item['id']}")] for item in items[:6]]
    rows.append([btn(tr("btn_cancel"), "adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def support_reply_kb(tr: Tr, user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[btn("✉️ رد على العميل", f"adm:reply:{user_id}")]]
    )


def admin_back(tr: Tr) -> InlineKeyboardMarkup:
    return back_only(tr, back="adm:menu")
