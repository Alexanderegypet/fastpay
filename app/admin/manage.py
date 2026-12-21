"""إدارة المحتوى من اللوحة: المنصات، أرقام الاستقبال، الحدود والرسوم، النصوص، الردود الجاهزة."""
from __future__ import annotations

import logging
from typing import Any

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.config import SETTING_BY_KEY, SETTING_DEFS, SettingDef
from app.database.repo import Repo
from app.database.settings import Settings
from app.keyboards.admin import (
    accounts_list,
    admin_back,
    canned_list,
    methods_list,
    methods_pick,
    platforms_list,
    settings_list,
    texts_list,
)
from app.keyboards.common import nav
from app.utils.i18n import TEXTS, Tr, esc
from app.utils.states import AdminFlow
from app.utils.ui import reply, show, toast
from app.utils.validators import parse_int, parse_number

logger = logging.getLogger(__name__)
router = Router(name="admin_manage")

TEXT_DEFS: list[SettingDef] = [d for d in SETTING_DEFS if d.group == "content"]


# ---------------------------------------------------------------- platforms
@router.callback_query(F.data == "adm:plat")
async def platforms_page(call: CallbackQuery, repo: Repo, tr: Tr) -> None:
    platforms = await repo.platforms(active_only=False)
    await show(call, tr("adm_platforms_title"), platforms_list(tr, platforms))
    await toast(call)


@router.callback_query(F.data == "adm:plat:add")
async def platform_add(call: CallbackQuery, state: FSMContext, tr: Tr) -> None:
    await state.set_state(AdminFlow.platform_name)
    await show(call, tr("adm_platform_name_ask"), nav(tr, back="adm:plat", cancel="adm:plat"))
    await toast(call)


@router.message(AdminFlow.platform_name)
async def platform_name_save(message: Message, state: FSMContext, repo: Repo, tr: Tr, user: dict[str, Any]) -> None:
    name = (message.text or "").strip()
    if not (2 <= len(name) <= 40):
        await reply(message, tr("adm_platform_name_ask"), nav(tr, back="adm:plat", cancel="adm:plat"))
        return
    await repo.platform_add(name)
    await repo.log_action(user["tg_id"], "add_platform", name)
    await state.clear()
    platforms = await repo.platforms(active_only=False)
    await reply(message, tr("adm_platform_added"), platforms_list(tr, platforms))


@router.callback_query(F.data.regexp(r"^adm:plat:\d+$"))
async def platform_toggle(call: CallbackQuery, repo: Repo, tr: Tr, user: dict[str, Any]) -> None:
    platform_id = int((call.data or "").split(":")[2])
    active = await repo.platform_toggle(platform_id)
    await repo.log_action(user["tg_id"], "toggle_platform", str(platform_id), "on" if active else "off")
    platforms = await repo.platforms(active_only=False)
    await show(call, tr("adm_platforms_title"), platforms_list(tr, platforms))
    await toast(call)


# ----------------------------------------------------------------- accounts
@router.callback_query(F.data == "adm:acc")
async def accounts_page(call: CallbackQuery, repo: Repo, tr: Tr) -> None:
    accounts = await repo.accounts_all()
    methods = await repo.methods(active_only=False)
    await show(call, tr("adm_accounts_title"), accounts_list(tr, accounts, methods))
    await toast(call)


@router.callback_query(F.data == "adm:methods")
async def methods_page(call: CallbackQuery, repo: Repo, tr: Tr) -> None:
    methods = await repo.methods(active_only=False)
    await show(call, "🏦 <b>طرق الدفع</b>\n(دوس لتشغيلها أو إيقافها)", methods_list(tr, methods))
    await toast(call)


@router.callback_query(F.data.startswith("adm:method:"))
async def method_toggle(call: CallbackQuery, repo: Repo, tr: Tr, user: dict[str, Any]) -> None:
    raw = (call.data or "").split(":")[2]
    if not raw.isdigit():
        await toast(call)
        return
    active = await repo.method_toggle(int(raw))
    await repo.log_action(user["tg_id"], "toggle_method", raw, "on" if active else "off")
    methods = await repo.methods(active_only=False)
    await show(call, "🏦 <b>طرق الدفع</b>\n(دوس لتشغيلها أو إيقافها)", methods_list(tr, methods))
    await toast(call)


@router.callback_query(F.data == "adm:acc:add")
async def account_add_start(call: CallbackQuery, repo: Repo, tr: Tr) -> None:
    methods = await repo.methods(active_only=False)
    await show(call, tr("adm_account_method_ask"), methods_pick(tr, methods))
    await toast(call)


@router.callback_query(F.data.startswith("adm:acc:m:"))
async def account_method(call: CallbackQuery, state: FSMContext, tr: Tr) -> None:
    code = (call.data or "").split(":", 3)[3]
    await state.set_state(AdminFlow.account_number)
    await state.update_data(method_code=code)
    await show(call, tr("adm_account_number_ask"), nav(tr, back="adm:acc", cancel="adm:acc"))
    await toast(call)


@router.message(AdminFlow.account_number)
async def account_number_save(message: Message, state: FSMContext, tr: Tr) -> None:
    number = (message.text or "").strip()
    if not (3 <= len(number) <= 40):
        await reply(message, tr("adm_account_number_ask"), nav(tr, back="adm:acc", cancel="adm:acc"))
        return
    await state.update_data(account_number=number)
    await state.set_state(AdminFlow.account_holder)
    await reply(message, tr("adm_account_holder_ask"), nav(tr, back="adm:acc", cancel="adm:acc"))


@router.message(AdminFlow.account_holder)
async def account_holder_save(
    message: Message, state: FSMContext, repo: Repo, tr: Tr, user: dict[str, Any]
) -> None:
    holder = (message.text or "").strip()[:60]
    data = await state.get_data()
    await repo.account_add(data.get("method_code", ""), data.get("account_number", ""), holder)
    await repo.log_action(user["tg_id"], "add_receiving_account", data.get("account_number", ""), holder)
    await state.clear()
    accounts = await repo.accounts_all()
    methods = await repo.methods(active_only=False)
    await reply(message, tr("adm_account_added"), accounts_list(tr, accounts, methods))


@router.callback_query(F.data.startswith("adm:acc:del:"))
async def account_delete(call: CallbackQuery, repo: Repo, tr: Tr, user: dict[str, Any]) -> None:
    raw = (call.data or "").split(":")[3]
    if not raw.isdigit():
        await toast(call)
        return
    await repo.account_delete(int(raw))
    await repo.log_action(user["tg_id"], "delete_receiving_account", raw)
    accounts = await repo.accounts_all()
    methods = await repo.methods(active_only=False)
    await show(call, tr("adm_accounts_title"), accounts_list(tr, accounts, methods))
    await toast(call)


# ----------------------------------------------------------------- settings
@router.callback_query(F.data == "adm:set")
async def settings_page(call: CallbackQuery, settings: Settings, tr: Tr) -> None:
    await show(call, tr("adm_settings_title"), settings_list(tr, settings.as_dict(), "limits"))
    await toast(call)


@router.callback_query(F.data.startswith("adm:set:grp:"))
async def settings_group(call: CallbackQuery, settings: Settings, tr: Tr) -> None:
    group = (call.data or "").split(":")[3]
    await show(call, tr("adm_settings_title"), settings_list(tr, settings.as_dict(), group))
    await toast(call)


@router.callback_query(F.data.startswith("adm:set:") & ~F.data.startswith("adm:set:grp:"))
async def setting_edit(call: CallbackQuery, state: FSMContext, settings: Settings, tr: Tr) -> None:
    key = (call.data or "").split(":", 2)[2]
    definition = SETTING_BY_KEY.get(key)
    if not definition:
        await toast(call)
        return
    await state.set_state(AdminFlow.setting_value)
    await state.update_data(setting_key=key, group=definition.group)
    label = definition.ar if tr.lang == "ar" else definition.en
    await show(
        call,
        tr("adm_setting_ask", label=esc(label), current=esc(settings.raw(key))),
        nav(tr, back="adm:set", cancel="adm:set"),
    )
    await toast(call)


@router.message(AdminFlow.setting_value)
async def setting_save(
    message: Message, state: FSMContext, settings: Settings, repo: Repo, tr: Tr, user: dict[str, Any]
) -> None:
    data = await state.get_data()
    key = data.get("setting_key", "")
    definition = SETTING_BY_KEY.get(key)
    if not definition:
        await state.clear()
        await reply(message, tr("adm_setting_invalid"), admin_back(tr))
        return

    raw = (message.text or "").strip()
    value: str | None = None
    if definition.kind == "int":
        parsed = parse_int(raw, 1, 100000)
        value = str(parsed) if parsed is not None else None
    elif definition.kind == "float":
        parsed_number = parse_number(raw)
        value = str(parsed_number) if parsed_number is not None else None
    else:
        value = raw[:2000]

    if value is None:
        await reply(message, tr("adm_setting_invalid"), nav(tr, back="adm:set", cancel="adm:set"))
        return

    await settings.set(key, value)
    await repo.log_action(user["tg_id"], "change_setting", key, value[:120])
    await state.clear()
    await reply(message, tr("adm_setting_saved"), settings_list(tr, settings.as_dict(), definition.group))


# -------------------------------------------------------------------- texts
@router.callback_query(F.data == "adm:txt")
async def texts_page(call: CallbackQuery, tr: Tr) -> None:
    await show(call, tr("adm_texts_title"), texts_list(tr, TEXT_DEFS))
    await toast(call)


@router.callback_query(F.data == "adm:txt:custom")
async def text_custom(call: CallbackQuery, state: FSMContext, tr: Tr) -> None:
    await state.set_state(AdminFlow.text_key)
    await show(
        call,
        "✏️ <b>تعديل نص واجهة</b>\n\nابعت مفتاح النص (زي <code>btn_topup</code> أو <code>welcome</code>).\n"
        "هتلاقي كل المفاتيح في ملف <code>app/utils/texts_ar.py</code>.",
        nav(tr, back="adm:txt", cancel="adm:txt"),
    )
    await toast(call)


@router.message(AdminFlow.text_key)
async def text_key_input(message: Message, state: FSMContext, settings: Settings, tr: Tr) -> None:
    key = (message.text or "").strip()
    if key not in TEXTS:
        await reply(message, "المفتاح ده مش موجود ❌\nابعت مفتاح صحيح.", nav(tr, back="adm:txt", cancel="adm:txt"))
        return
    await state.set_state(AdminFlow.text_value)
    await state.update_data(text_key=key, text_mode="i18n")
    await reply(
        message,
        f"{tr('adm_text_ask', label=esc(key))}\n\n<i>{esc(TEXTS[key].get(tr.lang, ''))}</i>",
        nav(tr, back="adm:txt", cancel="adm:txt"),
    )


@router.callback_query(F.data.startswith("adm:txt:"))
async def text_edit(call: CallbackQuery, state: FSMContext, settings: Settings, tr: Tr) -> None:
    key = (call.data or "").split(":", 2)[2]
    definition = SETTING_BY_KEY.get(key)
    if not definition:
        await toast(call)
        return
    await state.set_state(AdminFlow.text_value)
    await state.update_data(text_key=key, text_mode="content")
    label = definition.ar if tr.lang == "ar" else definition.en
    await show(call, tr("adm_text_ask", label=esc(label)), nav(tr, back="adm:txt", cancel="adm:txt"))
    await toast(call)


@router.message(AdminFlow.text_value)
async def text_save(
    message: Message, state: FSMContext, settings: Settings, repo: Repo, tr: Tr, user: dict[str, Any]
) -> None:
    body = (message.text or "").strip()
    data = await state.get_data()
    key = data.get("text_key", "")
    if not body or not key:
        await reply(message, tr("adm_text_ask", label=esc(key)), nav(tr, back="adm:txt", cancel="adm:txt"))
        return
    if data.get("text_mode") == "i18n":
        await settings.set(f"i18n.{key}.{tr.lang}", body[:4000])
    else:
        name = key.split(".", 1)[1] if "." in key else key
        await settings.set_content(name, tr.lang, body[:4000])
    await repo.log_action(user["tg_id"], "change_text", key, body[:120])
    await state.clear()
    await reply(message, tr("adm_setting_saved"), texts_list(tr, TEXT_DEFS))


# ------------------------------------------------------------ canned replies
@router.callback_query(F.data == "adm:canned")
async def canned_page(call: CallbackQuery, repo: Repo, tr: Tr) -> None:
    items = await repo.canned_all()
    await show(call, tr("adm_canned_title"), canned_list(tr, items))
    await toast(call)


@router.callback_query(F.data == "adm:canned:add")
async def canned_add_start(call: CallbackQuery, state: FSMContext, tr: Tr) -> None:
    await state.set_state(AdminFlow.canned_text)
    await show(call, tr("adm_canned_ask"), nav(tr, back="adm:canned", cancel="adm:canned"))
    await toast(call)


@router.message(AdminFlow.canned_text)
async def canned_add_save(message: Message, state: FSMContext, repo: Repo, tr: Tr) -> None:
    body = (message.text or "").strip()
    if not body:
        await reply(message, tr("adm_canned_ask"), nav(tr, back="adm:canned", cancel="adm:canned"))
        return
    await repo.canned_add(body[:500])
    await state.clear()
    items = await repo.canned_all()
    await reply(message, tr("adm_canned_added"), canned_list(tr, items))


@router.callback_query(F.data.startswith("adm:canned:del:"))
async def canned_delete(call: CallbackQuery, repo: Repo, tr: Tr) -> None:
    raw = (call.data or "").split(":")[3]
    if raw.isdigit():
        await repo.canned_delete(int(raw))
    items = await repo.canned_all()
    await show(call, tr("adm_canned_title"), canned_list(tr, items))
    await toast(call)
