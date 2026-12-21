"""مخطط قاعدة البيانات - مكتوب بحيث يشتغل زي ما هو على SQLite و PostgreSQL.

الفرق الوحيد بين الاتنين هو {ID} (عمود المفتاح الأساسي المتزايد)
وبلوك الـ triggers بتاع سجل الفلوس.
"""
from __future__ import annotations

SQLITE = "sqlite"
POSTGRES = "postgres"

_ID = {
    SQLITE: "INTEGER PRIMARY KEY AUTOINCREMENT",
    POSTGRES: "SERIAL PRIMARY KEY",
}

_TABLES: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS users (
        id {ID},
        tg_id BIGINT NOT NULL UNIQUE,
        username TEXT,
        first_name TEXT,
        lang TEXT NOT NULL DEFAULT 'ar',
        is_banned INTEGER NOT NULL DEFAULT 0,
        ban_reason TEXT,
        referred_by BIGINT,
        referral_rewarded INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        last_seen_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS admins (
        tg_id BIGINT PRIMARY KEY,
        name TEXT,
        added_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS platforms (
        id {ID},
        name_ar TEXT NOT NULL,
        name_en TEXT,
        emoji TEXT,
        is_active INTEGER NOT NULL DEFAULT 1,
        sort_order INTEGER NOT NULL DEFAULT 100,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS payment_methods (
        id {ID},
        code TEXT NOT NULL UNIQUE,
        name_ar TEXT NOT NULL,
        name_en TEXT,
        is_active INTEGER NOT NULL DEFAULT 1,
        sort_order INTEGER NOT NULL DEFAULT 10
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS receiving_accounts (
        id {ID},
        method_code TEXT NOT NULL,
        account_number TEXT NOT NULL,
        holder_name TEXT,
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS requests (
        id {ID},
        ref TEXT NOT NULL UNIQUE,
        user_id BIGINT NOT NULL,
        kind TEXT NOT NULL,
        platform_id INTEGER,
        platform_name TEXT,
        account TEXT NOT NULL,
        amount TEXT NOT NULL,
        fee TEXT NOT NULL DEFAULT '0',
        bonus TEXT NOT NULL DEFAULT '0',
        total TEXT NOT NULL DEFAULT '0',
        net TEXT NOT NULL DEFAULT '0',
        method_code TEXT,
        method_name TEXT,
        receive_account TEXT,
        status TEXT NOT NULL,
        reject_reason TEXT,
        proof_file_id TEXT,
        proof_hash TEXT,
        duplicate_of TEXT,
        admin_proof_file_id TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        expires_at TEXT,
        reviewed_by BIGINT,
        reviewed_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS money_log (
        id {ID},
        ref TEXT NOT NULL,
        user_id BIGINT NOT NULL,
        admin_id BIGINT,
        action TEXT NOT NULL,
        amount TEXT NOT NULL,
        status TEXT NOT NULL,
        note TEXT,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS referral_events (
        id {ID},
        referrer_id BIGINT NOT NULL,
        invited_id BIGINT NOT NULL,
        bonus TEXT NOT NULL,
        request_id INTEGER,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS support_messages (
        id {ID},
        user_id BIGINT NOT NULL,
        direction TEXT NOT NULL,
        body TEXT NOT NULL,
        admin_id BIGINT,
        is_read INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS canned_replies (
        id {ID},
        body TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS admin_actions (
        id {ID},
        admin_id BIGINT NOT NULL,
        action TEXT NOT NULL,
        target TEXT,
        detail TEXT,
        created_at TEXT NOT NULL
    )
    """,
)

_INDEXES: tuple[str, ...] = (
    "CREATE INDEX IF NOT EXISTS idx_requests_user ON requests (user_id, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_requests_status ON requests (status, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_requests_hash ON requests (proof_hash)",
    "CREATE INDEX IF NOT EXISTS idx_requests_account ON requests (account)",
    "CREATE INDEX IF NOT EXISTS idx_money_log_ref ON money_log (ref)",
    "CREATE INDEX IF NOT EXISTS idx_support_user ON support_messages (user_id, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_users_referred ON users (referred_by)",
    "CREATE INDEX IF NOT EXISTS idx_referral_referrer ON referral_events (referrer_id)",
)

_SQLITE_TRIGGERS: tuple[str, ...] = (
    """
    CREATE TRIGGER IF NOT EXISTS money_log_no_update
    BEFORE UPDATE ON money_log
    BEGIN
        SELECT RAISE(ABORT, 'money_log is append-only');
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS money_log_no_delete
    BEFORE DELETE ON money_log
    BEGIN
        SELECT RAISE(ABORT, 'money_log is append-only');
    END
    """,
)

_POSTGRES_APPEND_ONLY: tuple[str, ...] = (
    """
    CREATE OR REPLACE FUNCTION money_log_append_only() RETURNS trigger AS $$
    BEGIN
        RAISE EXCEPTION 'money_log is append-only';
    END;
    $$ LANGUAGE plpgsql
    """,
    "DROP TRIGGER IF EXISTS money_log_no_update ON money_log",
    "DROP TRIGGER IF EXISTS money_log_no_delete ON money_log",
    """
    CREATE TRIGGER money_log_no_update BEFORE UPDATE ON money_log
    FOR EACH ROW EXECUTE FUNCTION money_log_append_only()
    """,
    """
    CREATE TRIGGER money_log_no_delete BEFORE DELETE ON money_log
    FOR EACH ROW EXECUTE FUNCTION money_log_append_only()
    """,
)


def statements(dialect: str) -> list[str]:
    """كل أوامر إنشاء القاعدة بالترتيب."""
    ident = _ID[dialect]
    out: list[str] = []
    for template in _TABLES:
        out.append(template.format(ID=ident).strip())
    out.extend(_INDEXES)
    out.extend(_POSTGRES_APPEND_ONLY if dialect == POSTGRES else _SQLITE_TRIGGERS)
    return out
