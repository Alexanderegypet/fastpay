"""حالات المحادثة (FSM)."""
from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class TopUp(StatesGroup):
    platform = State()
    account = State()
    account_confirm = State()
    amount = State()
    method = State()
    proof = State()


class Withdraw(StatesGroup):
    platform = State()
    account = State()
    amount = State()
    method = State()
    confirm = State()


class Support(StatesGroup):
    message = State()


class AdminFlow(StatesGroup):
    reject_reason = State()
    customer_message = State()
    platform_name = State()
    account_method = State()
    account_number = State()
    account_holder = State()
    setting_value = State()
    text_value = State()
    text_key = State()
    search = State()
    ban_query = State()
    broadcast_text = State()
    broadcast_confirm = State()
    canned_text = State()
    proof_upload = State()
