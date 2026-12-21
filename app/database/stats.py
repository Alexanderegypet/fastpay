"""إحصائيات وبحث للأدمن."""
from __future__ import annotations

from typing import Any

from app.database.core import Database
from app.utils.clock import start_of_day_iso, start_of_month_iso
from app.utils.money import money
from app.database.repo import KIND_TOPUP, KIND_WITHDRAW, OPEN_STATUSES, STATUS_DONE


async def overview(db: Database) -> dict[str, Any]:
    today = int(
        await db.fetchval("SELECT COUNT(*) FROM requests WHERE created_at >= ?", (start_of_day_iso(),)) or 0
    )
    month = int(
        await db.fetchval("SELECT COUNT(*) FROM requests WHERE created_at >= ?", (start_of_month_iso(),)) or 0
    )
    total_topup = money(
        await db.fetchval(
            "SELECT COALESCE(SUM(CAST(amount AS REAL)), 0) FROM requests WHERE kind = ? AND status = ?",
            (KIND_TOPUP, STATUS_DONE),
        )
        or 0
    )
    total_withdraw = money(
        await db.fetchval(
            "SELECT COALESCE(SUM(CAST(net AS REAL)), 0) FROM requests WHERE kind = ? AND status = ?",
            (KIND_WITHDRAW, STATUS_DONE),
        )
        or 0
    )
    customers = int(await db.fetchval("SELECT COUNT(*) FROM users") or 0)
    pending = int(
        await db.fetchval("SELECT COUNT(*) FROM requests WHERE status IN (?, ?)", OPEN_STATUSES) or 0
    )
    top_platform_row = await db.fetchone(
        "SELECT platform_name, COUNT(*) AS total FROM requests WHERE platform_name IS NOT NULL "
        "GROUP BY platform_name ORDER BY total DESC LIMIT 1"
    )
    top_method_row = await db.fetchone(
        "SELECT method_name, COUNT(*) AS total FROM requests WHERE method_name IS NOT NULL "
        "GROUP BY method_name ORDER BY total DESC LIMIT 1"
    )
    return {
        "today": today,
        "month": month,
        "total_topup": total_topup,
        "total_withdraw": total_withdraw,
        "customers": customers,
        "pending": pending,
        "top_platform": (top_platform_row or {}).get("platform_name") or "-",
        "top_method": (top_method_row or {}).get("method_name") or "-",
    }


async def search(db: Database, query: str) -> dict[str, Any]:
    """بحث برقم الطلب أو رقم الحساب أو يوزر التليجرام."""
    value = (query or "").strip().lstrip("@")
    result: dict[str, Any] = {"requests": [], "users": []}
    if not value:
        return result

    upper = value.upper()
    if upper.startswith("FP-"):
        row = await db.fetchone("SELECT * FROM requests WHERE ref = ?", (upper,))
        if row:
            result["requests"].append(row)
        return result

    if value.isdigit():
        rows = await db.fetchall(
            "SELECT * FROM requests WHERE account = ? ORDER BY id DESC LIMIT 10", (value,)
        )
        result["requests"].extend(rows)
        if not rows:
            users = await db.fetchall(
                "SELECT * FROM users WHERE tg_id = ?", (int(value),)
            )
            result["users"].extend(users)

    users = await db.fetchall(
        "SELECT * FROM users WHERE LOWER(username) = LOWER(?) LIMIT 5", (value,)
    )
    result["users"].extend(users)
    return result


async def user_summary(db: Database, tg_id: int) -> dict[str, Any] | None:
    user = await db.fetchone("SELECT * FROM users WHERE tg_id = ?", (tg_id,))
    if not user:
        return None
    count = int(
        await db.fetchval("SELECT COUNT(*) FROM requests WHERE user_id = ?", (tg_id,)) or 0
    )
    user["requests_count"] = count
    return user
