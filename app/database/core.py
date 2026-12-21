"""طبقة الاتصال بقاعدة البيانات.

SQLite (aiosqlite) افتراضيًا، و PostgreSQL (asyncpg) لو DATABASE_URL اتغيّر.
كل الكود التاني بيتعامل مع نفس الدوال، فالنقل لـ PostgreSQL = تغيير سطر في .env.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Iterable, Sequence

from app.config import BASE_DIR
from app.database import schema

logger = logging.getLogger(__name__)


class Database:
    def __init__(self, url: str) -> None:
        self.url = url
        self.is_postgres = url.startswith(("postgres://", "postgresql://"))
        self.dialect = schema.POSTGRES if self.is_postgres else schema.SQLITE
        self._conn: Any = None
        self._pool: Any = None

    # ------------------------------------------------------------------ paths
    @property
    def sqlite_path(self) -> Path | None:
        if self.is_postgres:
            return None
        raw = self.url
        for prefix in ("sqlite:///", "sqlite://", "sqlite:"):
            if raw.startswith(prefix):
                raw = raw[len(prefix):]
                break
        path = Path(raw or "data/fastpay.db")
        if not path.is_absolute():
            path = BASE_DIR / path
        return path

    # -------------------------------------------------------------- lifecycle
    async def connect(self) -> None:
        if self.is_postgres:
            import asyncpg  # مستورد هنا عشان SQLite ميعتمدش عليه

            self._pool = await asyncpg.create_pool(dsn=self.url, min_size=1, max_size=10, command_timeout=30)
            logger.info("اتصلت بـ PostgreSQL")
            return

        import aiosqlite

        path = self.sqlite_path
        assert path is not None
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA journal_mode=WAL")
        await self._conn.execute("PRAGMA foreign_keys=ON")
        await self._conn.execute("PRAGMA busy_timeout=5000")
        await self._conn.commit()
        logger.info("اتصلت بقاعدة SQLite: %s", path)

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None
        if self._conn is not None:
            await self._conn.close()
            self._conn = None

    # --------------------------------------------------------------- internals
    def _adapt(self, sql: str, params: Sequence[Any]) -> str:
        """تحويل ? لـ $1,$2... في PostgreSQL."""
        if not self.is_postgres:
            return sql
        out: list[str] = []
        index = 1
        for char in sql:
            if char == "?":
                out.append(f"${index}")
                index += 1
            else:
                out.append(char)
        return "".join(out)

    @staticmethod
    def _row_to_dict(row: Any) -> dict[str, Any]:
        if row is None:
            return {}
        if isinstance(row, dict):
            return dict(row)
        return {k: row[k] for k in row.keys()}

    def _with_returning(self, sql: str) -> str:
        stripped = sql.strip().rstrip(";")
        if stripped.lower().startswith("insert") and "returning" not in stripped.lower():
            return f"{stripped} RETURNING id"
        return stripped

    # ----------------------------------------------------------------- queries
    async def execute(self, sql: str, params: Sequence[Any] = ()) -> int | None:
        """INSERT/UPDATE/DELETE. بيرجع id الصف الجديد لو كان INSERT."""
        if self.is_postgres:
            assert self._pool is not None
            async with self._pool.acquire() as conn:
                if sql.strip().lower().startswith("insert"):
                    return await conn.fetchval(self._adapt(self._with_returning(sql), params), *params)
                await conn.execute(self._adapt(sql, params), *params)
                return None

        assert self._conn is not None
        cursor = await self._conn.execute(sql, tuple(params))
        await self._conn.commit()
        new_id = cursor.lastrowid
        await cursor.close()
        return new_id

    async def executemany(self, sql: str, rows: Iterable[Sequence[Any]]) -> None:
        rows = list(rows)
        if not rows:
            return
        if self.is_postgres:
            assert self._pool is not None
            async with self._pool.acquire() as conn:
                await conn.executemany(self._adapt(sql, rows[0]), [tuple(r) for r in rows])
            return
        assert self._conn is not None
        await self._conn.executemany(sql, [tuple(r) for r in rows])
        await self._conn.commit()

    async def fetchall(self, sql: str, params: Sequence[Any] = ()) -> list[dict[str, Any]]:
        if self.is_postgres:
            assert self._pool is not None
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(self._adapt(sql, params), *params)
            return [dict(row) for row in rows]

        assert self._conn is not None
        cursor = await self._conn.execute(sql, tuple(params))
        rows = await cursor.fetchall()
        await cursor.close()
        return [self._row_to_dict(row) for row in rows]

    async def fetchone(self, sql: str, params: Sequence[Any] = ()) -> dict[str, Any] | None:
        rows = await self.fetchall(sql, params)
        return rows[0] if rows else None

    async def fetchval(self, sql: str, params: Sequence[Any] = (), default: Any = None) -> Any:
        row = await self.fetchone(sql, params)
        if not row:
            return default
        value = next(iter(row.values()))
        return default if value is None else value

    # ------------------------------------------------------------------ schema
    async def init_schema(self) -> None:
        for statement in schema.statements(self.dialect):
            if self.is_postgres:
                assert self._pool is not None
                async with self._pool.acquire() as conn:
                    await conn.execute(statement)
            else:
                assert self._conn is not None
                await self._conn.executescript(statement)
        logger.info("مخطط قاعدة البيانات جاهز (%s)", self.dialect)
