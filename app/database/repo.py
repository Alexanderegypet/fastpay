"""كل استعلامات قاعدة البيانات في مكان واحد."""
from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any, Sequence

from app.database.core import Database
from app.utils.clock import days_ago_iso, now_utc, to_iso
from app.utils.money import money
from app.utils.refs import new_candidates

logger = logging.getLogger(__name__)

STATUS_AWAITING = "awaiting_payment"
STATUS_PENDING = "pending"
STATUS_DONE = "done"
STATUS_REJECTED = "rejected"
STATUS_EXPIRED = "expired"

OPEN_STATUSES = (STATUS_AWAITING, STATUS_PENDING)
KIND_TOPUP = "topup"
KIND_WITHDRAW = "withdraw"


class Repo:
    def __init__(self, db: Database) -> None:
        self.db = db

    # ------------------------------------------------------------------ users
    async def user_get(self, tg_id: int) -> dict[str, Any] | None:
        return await self.db.fetchone("SELECT * FROM users WHERE tg_id = ?", (tg_id,))

    async def user_touch(
        self, tg_id: int, username: str | None, first_name: str | None, default_lang: str = "ar"
    ) -> tuple[dict[str, Any], bool]:
        now = to_iso()
        row = await self.user_get(tg_id)
        if row:
            if row.get("username") != username or row.get("first_name") != first_name:
                await self.db.execute(
                    "UPDATE users SET username = ?, first_name = ?, last_seen_at = ? WHERE tg_id = ?",
                    (username, first_name, now, tg_id),
                )
                row["username"] = username
                row["first_name"] = first_name
            else:
                await self.db.execute("UPDATE users SET last_seen_at = ? WHERE tg_id = ?", (now, tg_id))
            row["last_seen_at"] = now
            return row, False

        await self.db.execute(
            "INSERT INTO users (tg_id, username, first_name, lang, is_banned, created_at, last_seen_at) "
            "VALUES (?, ?, ?, ?, 0, ?, ?)",
            (tg_id, username, first_name, default_lang, now, now),
        )
        created = await self.user_get(tg_id)
        return (created or {}), True

    async def user_set_lang(self, tg_id: int, lang: str) -> None:
        await self.db.execute("UPDATE users SET lang = ? WHERE tg_id = ?", (lang, tg_id))

    async def user_set_referrer(self, tg_id: int, referrer_tg_id: int) -> bool:
        if tg_id == referrer_tg_id:
            return False
        row = await self.user_get(tg_id)
        if not row or row.get("referred_by"):
            return False
        if not await self.user_get(referrer_tg_id):
            return False
        await self.db.execute("UPDATE users SET referred_by = ? WHERE tg_id = ?", (referrer_tg_id, tg_id))
        return True

    async def user_set_ban(self, tg_id: int, banned: bool, reason: str | None = None) -> None:
        await self.db.execute(
            "UPDATE users SET is_banned = ?, ban_reason = ? WHERE tg_id = ?",
            (1 if banned else 0, reason, tg_id),
        )

    async def user_by_username(self, username: str) -> dict[str, Any] | None:
        return await self.db.fetchone(
            "SELECT * FROM users WHERE LOWER(username) = LOWER(?) ORDER BY last_seen_at DESC", (username,)
        )

    async def user_count(self) -> int:
        return int(await self.db.fetchval("SELECT COUNT(*) FROM users") or 0)

    async def user_ids(self, segment: str = "all") -> list[int]:
        if segment == "active":
            rows = await self.db.fetchall(
                "SELECT tg_id FROM users WHERE is_banned = 0 AND last_seen_at >= ?", (days_ago_iso(7),)
            )
        elif segment == "pending":
            rows = await self.db.fetchall(
                "SELECT DISTINCT u.tg_id FROM users u JOIN requests r ON r.user_id = u.tg_id "
                "WHERE u.is_banned = 0 AND r.status IN (?, ?)",
                OPEN_STATUSES,
            )
        elif segment == "topup":
            rows = await self.db.fetchall(
                "SELECT DISTINCT u.tg_id FROM users u JOIN requests r ON r.user_id = u.tg_id "
                "WHERE u.is_banned = 0 AND r.kind = ? AND r.status = ?",
                (KIND_TOPUP, STATUS_DONE),
            )
        else:
            rows = await self.db.fetchall("SELECT tg_id FROM users WHERE is_banned = 0")
        return [int(row["tg_id"]) for row in rows]

    # ----------------------------------------------------------------- admins
    async def is_admin(self, tg_id: int | None) -> bool:
        if not tg_id:
            return False
        found = await self.db.fetchval("SELECT 1 FROM admins WHERE tg_id = ?", (tg_id,))
        return bool(found)

    async def admin_ids(self) -> list[int]:
        rows = await self.db.fetchall("SELECT tg_id FROM admins")
        return [int(row["tg_id"]) for row in rows]

    async def admin_add(self, tg_id: int, name: str = "") -> None:
        await self.db.execute(
            "INSERT INTO admins (tg_id, name, added_at) VALUES (?, ?, ?) ON CONFLICT (tg_id) DO NOTHING",
            (tg_id, name, to_iso()),
        )

    async def log_action(self, admin_id: int, action: str, target: str | None = None, detail: str | None = None) -> None:
        await self.db.execute(
            "INSERT INTO admin_actions (admin_id, action, target, detail, created_at) VALUES (?, ?, ?, ?, ?)",
            (admin_id, action, target, detail, to_iso()),
        )

    # -------------------------------------------------------------- platforms
    async def platforms(self, active_only: bool = True) -> list[dict[str, Any]]:
        sql = "SELECT * FROM platforms"
        if active_only:
            sql += " WHERE is_active = 1"
        sql += " ORDER BY sort_order, id"
        return await self.db.fetchall(sql)

    async def platform_get(self, platform_id: int) -> dict[str, Any] | None:
        return await self.db.fetchone("SELECT * FROM platforms WHERE id = ?", (platform_id,))

    async def platform_add(self, name_ar: str, name_en: str | None = None, emoji: str = "🔹") -> int | None:
        order = int(await self.db.fetchval("SELECT COALESCE(MAX(sort_order), 0) FROM platforms") or 0) + 10
        return await self.db.execute(
            "INSERT INTO platforms (name_ar, name_en, emoji, is_active, sort_order, created_at) VALUES (?, ?, ?, 1, ?, ?)",
            (name_ar, name_en or name_ar, emoji, order, to_iso()),
        )

    async def platform_toggle(self, platform_id: int) -> bool:
        row = await self.platform_get(platform_id)
        if not row:
            return False
        new_value = 0 if row["is_active"] else 1
        await self.db.execute("UPDATE platforms SET is_active = ? WHERE id = ?", (new_value, platform_id))
        return bool(new_value)

    # --------------------------------------------------------- payment methods
    async def methods(self, active_only: bool = True) -> list[dict[str, Any]]:
        sql = "SELECT * FROM payment_methods"
        if active_only:
            sql += " WHERE is_active = 1"
        sql += " ORDER BY sort_order, id"
        return await self.db.fetchall(sql)

    async def method_toggle(self, method_id: int) -> bool:
        row = await self.db.fetchone("SELECT * FROM payment_methods WHERE id = ?", (method_id,))
        if not row:
            return False
        new_value = 0 if row["is_active"] else 1
        await self.db.execute("UPDATE payment_methods SET is_active = ? WHERE id = ?", (new_value, method_id))
        return bool(new_value)

    async def method_get(self, code: str) -> dict[str, Any] | None:
        return await self.db.fetchone("SELECT * FROM payment_methods WHERE code = ?", (code,))

    # ------------------------------------------------------ receiving accounts
    async def accounts_all(self) -> list[dict[str, Any]]:
        return await self.db.fetchall(
            "SELECT * FROM receiving_accounts WHERE is_active = 1 ORDER BY method_code, id"
        )

    async def account_for(self, method_code: str) -> dict[str, Any] | None:
        return await self.db.fetchone(
            "SELECT * FROM receiving_accounts WHERE method_code = ? AND is_active = 1 ORDER BY id LIMIT 1",
            (method_code,),
        )

    async def account_add(self, method_code: str, number: str, holder: str) -> int | None:
        return await self.db.execute(
            "INSERT INTO receiving_accounts (method_code, account_number, holder_name, is_active, created_at) "
            "VALUES (?, ?, ?, 1, ?)",
            (method_code, number, holder, to_iso()),
        )

    async def account_delete(self, account_id: int) -> None:
        await self.db.execute("DELETE FROM receiving_accounts WHERE id = ?", (account_id,))

    # --------------------------------------------------------------- requests
    async def count_open_requests(self, user_id: int) -> int:
        return int(
            await self.db.fetchval(
                "SELECT COUNT(*) FROM requests WHERE user_id = ? AND status IN (?, ?)", (user_id, *OPEN_STATUSES)
            )
            or 0
        )

    async def request_create(self, data: dict[str, Any]) -> dict[str, Any] | None:
        now = to_iso()
        for ref in new_candidates(6):
            try:
                new_id = await self.db.execute(
                    "INSERT INTO requests (ref, user_id, kind, platform_id, platform_name, account, amount, fee, bonus, "
                    "total, net, method_code, method_name, receive_account, status, proof_file_id, proof_hash, "
                    "duplicate_of, created_at, updated_at, expires_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        ref,
                        data["user_id"],
                        data["kind"],
                        data.get("platform_id"),
                        data.get("platform_name"),
                        data["account"],
                        str(money(data["amount"])),
                        str(money(data.get("fee", 0))),
                        str(money(data.get("bonus", 0))),
                        str(money(data.get("total", 0))),
                        str(money(data.get("net", 0))),
                        data.get("method_code"),
                        data.get("method_name"),
                        data.get("receive_account"),
                        data.get("status", STATUS_PENDING),
                        data.get("proof_file_id"),
                        data.get("proof_hash"),
                        data.get("duplicate_of"),
                        now,
                        now,
                        data.get("expires_at"),
                    ),
                )
                return await self.request_get(int(new_id or 0))
            except Exception as exc:  # noqa: BLE001 - تصادم في الـ ref
                if "unique" in str(exc).lower() or "duplicate" in str(exc).lower():
                    continue
                logger.exception("فشل إنشاء الطلب")
                raise
        logger.error("مقدرتش أطلع رقم طلب فريد بعد 6 محاولات")
        return None

    async def request_get(self, request_id: int) -> dict[str, Any] | None:
        return await self.db.fetchone("SELECT * FROM requests WHERE id = ?", (request_id,))

    async def request_by_ref(self, ref: str) -> dict[str, Any] | None:
        return await self.db.fetchone("SELECT * FROM requests WHERE ref = ?", (ref.strip().upper(),))

    async def request_set_status(
        self, request_id: int, status: str, admin_id: int | None = None, reason: str | None = None
    ) -> None:
        await self.db.execute(
            "UPDATE requests SET status = ?, reviewed_by = ?, reviewed_at = ?, reject_reason = ?, updated_at = ? "
            "WHERE id = ?",
            (status, admin_id, to_iso(), reason, to_iso(), request_id),
        )

    async def request_attach_proof(self, request_id: int, file_id: str, proof_hash: str | None) -> None:
        await self.db.execute(
            "UPDATE requests SET proof_file_id = ?, proof_hash = ?, status = ?, updated_at = ?, expires_at = NULL "
            "WHERE id = ?",
            (file_id, proof_hash, STATUS_PENDING, to_iso(), request_id),
        )

    async def request_attach_admin_proof(self, request_id: int, file_id: str) -> None:
        await self.db.execute(
            "UPDATE requests SET admin_proof_file_id = ?, updated_at = ? WHERE id = ?", (file_id, to_iso(), request_id)
        )

    async def requests_for_user(self, user_id: int, limit: int = 10) -> list[dict[str, Any]]:
        return await self.db.fetchall(
            "SELECT * FROM requests WHERE user_id = ? ORDER BY id DESC LIMIT ?", (user_id, limit)
        )

    async def requests_pending(self, limit: int = 20) -> list[dict[str, Any]]:
        return await self.db.fetchall(
            "SELECT * FROM requests WHERE status IN (?, ?) ORDER BY id ASC LIMIT ?", (*OPEN_STATUSES, limit)
        )

    async def requests_pending_count(self) -> int:
        return int(
            await self.db.fetchval("SELECT COUNT(*) FROM requests WHERE status IN (?, ?)", OPEN_STATUSES) or 0
        )

    async def find_by_proof_hash(self, proof_hash: str) -> dict[str, Any] | None:
        return await self.db.fetchone(
            "SELECT * FROM requests WHERE proof_hash = ? ORDER BY id DESC LIMIT 1", (proof_hash,)
        )

    async def expire_overdue(self) -> list[dict[str, Any]]:
        now = to_iso()
        rows = await self.db.fetchall(
            "SELECT * FROM requests WHERE status = ? AND expires_at IS NOT NULL AND expires_at < ?",
            (STATUS_AWAITING, now),
        )
        for row in rows:
            await self.db.execute(
                "UPDATE requests SET status = ?, updated_at = ? WHERE id = ?", (STATUS_EXPIRED, now, row["id"])
            )
            row["status"] = STATUS_EXPIRED
        return rows

    async def requests_since(self, since_iso: str | None = None, until_iso: str | None = None) -> list[dict[str, Any]]:
        sql = "SELECT * FROM requests WHERE 1 = 1"
        params: list[Any] = []
        if since_iso:
            sql += " AND created_at >= ?"
            params.append(since_iso)
        if until_iso:
            sql += " AND created_at < ?"
            params.append(until_iso)
        sql += " ORDER BY id DESC"
        return await self.db.fetchall(sql, tuple(params))

    # -------------------------------------------------------------- money log
    async def money_log_add(
        self,
        ref: str,
        user_id: int,
        action: str,
        amount: Decimal | float | str,
        status: str,
        admin_id: int | None = None,
        note: str | None = None,
    ) -> None:
        await self.db.execute(
            "INSERT INTO money_log (ref, user_id, admin_id, action, amount, status, note, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (ref, user_id, admin_id, action, str(money(amount)), status, note, to_iso()),
        )

    async def money_log_for(self, ref: str) -> list[dict[str, Any]]:
        return await self.db.fetchall("SELECT * FROM money_log WHERE ref = ? ORDER BY id", (ref,))

    # -------------------------------------------------------------- referrals
    async def referral_stats(self, user_id: int) -> tuple[int, Decimal]:
        count = int(
            await self.db.fetchval("SELECT COUNT(*) FROM users WHERE referred_by = ?", (user_id,)) or 0
        )
        total = await self.db.fetchval(
            "SELECT COALESCE(SUM(CAST(bonus AS REAL)), 0) FROM referral_events WHERE referrer_id = ?", (user_id,)
        )
        return count, money(total or 0)

    async def referral_add(self, referrer_id: int, invited_id: int, bonus: Decimal, request_id: int | None) -> None:
        await self.db.execute(
            "INSERT INTO referral_events (referrer_id, invited_id, bonus, request_id, created_at) VALUES (?, ?, ?, ?, ?)",
            (referrer_id, invited_id, str(money(bonus)), request_id, to_iso()),
        )

    async def user_reward_referral(self, invited_id: int) -> None:
        await self.db.execute("UPDATE users SET referral_rewarded = 1 WHERE tg_id = ?", (invited_id,))

    # ---------------------------------------------------------------- support
    async def support_add(
        self, user_id: int, direction: str, body: str, admin_id: int | None = None
    ) -> None:
        await self.db.execute(
            "INSERT INTO support_messages (user_id, direction, body, admin_id, is_read, created_at) "
            "VALUES (?, ?, ?, ?, 0, ?)",
            (user_id, direction, body, admin_id, to_iso()),
        )

    async def support_thread(self, user_id: int, limit: int = 20) -> list[dict[str, Any]]:
        return await self.db.fetchall(
            "SELECT * FROM support_messages WHERE user_id = ? ORDER BY id DESC LIMIT ?", (user_id, limit)
        )

    async def canned_all(self) -> list[dict[str, Any]]:
        return await self.db.fetchall("SELECT * FROM canned_replies ORDER BY id")

    async def canned_add(self, body: str) -> None:
        await self.db.execute("INSERT INTO canned_replies (body, created_at) VALUES (?, ?)", (body, to_iso()))

    async def canned_delete(self, canned_id: int) -> None:
        await self.db.execute("DELETE FROM canned_replies WHERE id = ?", (canned_id,))
