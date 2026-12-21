"""التحقق إن الملف المرفوع صورة فعلًا (مش بالامتداد ولا بالـ mime بس)."""
from __future__ import annotations

import hashlib

MAX_IMAGE_BYTES_DEFAULT = 8 * 1024 * 1024

_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"\xff\xd8\xff", "jpeg"),
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"GIF87a", "gif"),
    (b"GIF89a", "gif"),
    (b"BM", "bmp"),
)


def sniff_image(data: bytes) -> str | None:
    """بيرجع نوع الصورة لو البايتات بتبدأ ببصمة صورة معروفة."""
    if not data or len(data) < 12:
        return None
    for signature, kind in _SIGNATURES:
        if data.startswith(signature):
            return kind
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data[4:8] == b"ftyp":
        brand = data[8:12]
        if brand in (b"heic", b"heix", b"hevc", b"mif1", b"msf1", b"avif"):
            return "heic"
    return None


def is_image(data: bytes) -> bool:
    return sniff_image(data) is not None


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def size_ok(size: int, max_mb: int) -> bool:
    return 0 < size <= max_mb * 1024 * 1024
