"""توليد أرقام طلبات فريدة زي  FP-7K3M-9Q2."""
from __future__ import annotations

import secrets
from datetime import datetime, timezone

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # من غير حروف/أرقام بتتلخبط


def _chunk(size: int = 4) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(size))


def new_ref() -> str:
    """FP-YYMMDD-XXXX"""
    stamp = datetime.now(timezone.utc).strftime("%y%m%d")
    return f"FP-{stamp}-{_chunk(4)}"


def new_candidates(count: int = 5):
    """أرقام بديلة لو حصل تصادم (العمود ref عليه UNIQUE)."""
    for _ in range(count):
        yield new_ref()
