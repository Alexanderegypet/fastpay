"""اختبار تشغيل كامل من غير تليجرام: بيبني البوت، ويبعت updates وهمية، ويتأكد من النتيجة.

    python tests/smoke_test.py

مش محتاج توكن حقيقي - كل النداءات بتتسجل في FakeSession.
"""
from __future__ import annotations

import asyncio
import base64
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from aiogram import Bot  # noqa: E402
from aiogram.client.session.base import BaseSession  # noqa: E402
from aiogram.types import File, Message, Update, User  # noqa: E402

from app.bot import App, create_bot  # noqa: E402
from app.config import Config  # noqa: E402
from app.utils import i18n  # noqa: E402

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg=="
)
CUSTOMER = 222222222
ADMIN = 111111111


class FakeSession(BaseSession):
    """بيسجل كل نداء لتيليجرام وبيرجع ردود وهمية."""

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self._message_id = 1000

    def _fake_message(self, chat_id: int = CUSTOMER) -> Message:
        self._message_id += 1
        return Message.model_validate(
            {
                "message_id": self._message_id,
                "date": int(datetime.now(timezone.utc).timestamp()),
                "chat": {"id": chat_id, "type": "private"},
                "text": "ok",
            }
        )

    async def make_request(self, bot: Bot, method: Any, timeout: float | None = None) -> Any:
        name = type(method).__name__
        payload = method.model_dump(exclude_none=True)
        self.calls.append((name, payload))

        if name == "GetMe":
            return User.model_validate({"id": bot.id, "is_bot": True, "first_name": "FastPay", "username": "fastpay_test_bot"})
        if name == "GetFile":
            return File(file_id=payload.get("file_id", "f"), file_unique_id="u", file_size=len(PNG), file_path="photos/p.png")
        if name in {
            "SendMessage",
            "SendPhoto",
            "SendDocument",
            "EditMessageText",
            "EditMessageCaption",
            "CopyMessage",
            "ForwardMessage",
        }:
            return self._fake_message(int(payload.get("chat_id") or CUSTOMER))
        if name == "AnswerCallbackQuery":
            return True
        return True

    async def stream_content(self, url: str, timeout: int = 30, chunk_size: int = 65536, **_: Any):
        yield PNG

    async def close(self) -> None:
        return None

    # ------------------------------------------------------------------ helpers
    def texts(self, name: str | None = None) -> list[str]:
        out: list[str] = []
        for call_name, payload in self.calls:
            if name and call_name != name:
                continue
            out.append(payload.get("text") or payload.get("caption") or "")
        return out

    def last(self, name: str) -> dict[str, Any]:
        for call_name, payload in reversed(self.calls):
            if call_name == name:
                return payload
        return {}

    def clear(self) -> None:
        self.calls.clear()


class Harness:
    def __init__(self, app: App, session: FakeSession) -> None:
        self.app = app
        self.session = session
        self.update_id = 0
        self.msg_id = 0

    async def feed(self, payload: dict[str, Any]) -> None:
        assert self.app.dp and self.app.bot
        self.update_id += 1
        raw = {"update_id": self.update_id, **payload}
        update = Update.model_validate(raw, context={"bot": self.app.bot})
        await self.app.dp.feed_update(self.app.bot, update)

    def _user(self, tg_id: int, name: str = "Tester", username: str = "tester") -> dict[str, Any]:
        return {"id": tg_id, "is_bot": False, "first_name": name, "username": username, "language_code": "ar"}

    async def message(self, text: str, tg_id: int = CUSTOMER, username: str = "tester", photo: bool = False) -> None:
        self.msg_id += 1
        message: dict[str, Any] = {
            "message_id": self.msg_id,
            "date": int(datetime.now(timezone.utc).timestamp()),
            "chat": {"id": tg_id, "type": "private"},
            "from": self._user(tg_id, username=username),
        }
        if photo:
            message["photo"] = [
                {"file_id": "AgAC-photo-1", "file_unique_id": "u1", "width": 800, "height": 600, "file_size": len(PNG)}
            ]
        else:
            message["text"] = text
        await self.feed({"message": message})

    async def callback(self, data: str, tg_id: int = CUSTOMER, username: str = "tester") -> None:
        self.msg_id += 1
        await self.feed(
            {
                "callback_query": {
                    "id": f"cb{self.update_id}",
                    "from": self._user(tg_id, username=username),
                    "chat_instance": "ci-1",
                    "data": data,
                    "message": {
                        "message_id": self.msg_id,
                        "date": int(datetime.now(timezone.utc).timestamp()),
                        "chat": {"id": tg_id, "type": "private"},
                        "text": "menu",
                    },
                }
            }
        )


def build_config(db_path: Path) -> Config:
    return Config(
        bot_token="123456789:AAHtestTokenForLocalBootCheckOnly",
        admin_ids=(ADMIN,),
        admin_chat_id=ADMIN,
        admin_group_id=None,
        database_url=f"sqlite:///{db_path}",
        run_mode="polling",
        webhook_base="",
        webhook_path="/webhook",
        webhook_secret="",
        host="127.0.0.1",
        port=8080,
        timezone="Africa/Cairo",
        default_lang="ar",
        max_upload_mb=8,
        backup_interval_hours=6,
        backup_keep=5,
        log_level="WARNING",
    )


PASSED: list[str] = []


def check(condition: bool, label: str) -> None:
    if not condition:
        raise AssertionError(f"❌ {label}")
    PASSED.append(label)
    print(f"✅ {label}")


async def main() -> int:
    db_path = Path("/tmp/fastpay-smoke.db")
    for suffix in ("", "-wal", "-shm"):
        Path(str(db_path) + suffix).unlink(missing_ok=True)

    cfg = build_config(db_path)
    app = App(cfg)
    await app.setup(strict=False)
    session = FakeSession()
    assert app.bot is not None
    app.bot.session = session
    harness = Harness(app, session)

    check(i18n.audit() == [], "كل مفاتيح الترجمة موجودة بالعربي والإنجليزي")

    # ---------------------------------------------------------------- /start
    session.clear()
    await harness.message("/start")
    check(any("فاست باي" in text for text in session.texts("SendMessage")), "/start بيرد بالترحيب العربي")
    user = await app.repo.user_get(CUSTOMER)
    check(user is not None and user["lang"] == "ar", "العميل اتسجل في قاعدة البيانات")

    # ------------------------------------------------------------ شحن رصيد
    session.clear()
    await harness.callback("menu:topup")
    check(any("المنصة" in text for text in session.texts("EditMessageText")), "شاشة اختيار المنصة ظهرت")

    await harness.callback("tu:plat:1")
    await harness.message("01012345678")
    check(any("01012345678" in text for text in session.texts("SendMessage")), "خطوة تأكيد رقم الحساب بتعيد الرقم")

    await harness.callback("tu:acc:ok")
    await harness.message("200")
    summary = session.last("SendMessage") or session.last("EditMessageText")
    check("200" in (summary.get("text") or ""), "ملخص المبلغ ظهر قبل التأكيد")

    await harness.callback("tu:ok")
    await harness.callback("tu:method:vodafone_cash")
    requests = await app.repo.requests_for_user(CUSTOMER)
    check(len(requests) == 1 and requests[0]["status"] == "awaiting_payment", "الطلب اتعمل بحالة بانتظار الدفع")
    ref = requests[0]["ref"]
    check(ref.startswith("FP-"), f"رقم الطلب فريد: {ref}")
    pay_text = (session.last("EditMessageText") or {}).get("text", "")
    check("01000000000" in pay_text, "رقم الاستقبال ظهر للعميل")

    # ------------------------------------------------------- إثبات التحويل
    session.clear()
    await harness.message("", photo=True)
    request = await app.repo.request_by_ref(ref)
    check(request is not None and request["status"] == "pending", "الطلب بقى قيد المراجعة بعد الصورة")
    check(bool(request and request["proof_hash"]), "بصمة الصورة اتخزنت (لكشف التكرار)")
    check(bool(session.last("SendPhoto")), "الطلب اتبعت للأدمن بالصورة")

    # -------------------------------------------------------- لوحة الأدمن
    session.clear()
    await harness.callback("adm:menu", tg_id=CUSTOMER)
    check("🔒" in (session.last("AnswerCallbackQuery") or {}).get("text", ""), "عميل عادي مش قادر يدخل اللوحة")

    session.clear()
    await harness.message("/admin", tg_id=ADMIN, username="owner")
    check("لوحة الأدمن" in (session.last("SendMessage") or {}).get("text", ""), "الأدمن دخل لوحة التحكم")

    await harness.callback("adm:pending", tg_id=ADMIN, username="owner")
    check(ref in str(session.last("EditMessageText")), "الطلب ظاهر في قايمة قيد المراجعة")

    session.clear()
    await harness.callback(f"adm:req:{request['id']}:ok", tg_id=ADMIN, username="owner")
    done = await app.repo.request_by_ref(ref)
    check(done is not None and done["status"] == "done", "الأدمن أكد الطلب")
    check(any("تم شحن رصيدك" in text for text in session.texts("SendMessage")), "العميل اتبلغ بنجاح الشحن")
    logs = await app.repo.money_log_for(ref)
    check(len(logs) >= 2, "سجل الفلوس فيه إنشاء + اعتماد (append-only)")

    # ------------------------------------------------------------ طلباتي
    session.clear()
    await harness.callback("menu:orders")
    check(ref in str(session.last("EditMessageText")), "الطلب ظاهر في طلباتي")

    # ------------------------------------------------------------- السحب
    session.clear()
    await harness.callback("menu:withdraw")
    await harness.callback("wd:plat:1")
    await harness.message("01098765432")
    await harness.message("300")
    await harness.callback("wd:method:vodafone_cash")
    check("300" in ((session.last("EditMessageText") or {}).get("text") or ""), "ملخص السحب ظهر قبل التأكيد")
    await harness.callback("wd:ok")
    withdrawals = [r for r in await app.repo.requests_for_user(CUSTOMER) if r["kind"] == "withdraw"]
    check(len(withdrawals) == 1 and withdrawals[0]["status"] == "pending", "طلب السحب اتعمل قيد المراجعة")

    # ---------------------------------------- تنفيذ السحب بإثبات التحويل
    wd = withdrawals[0]
    session.clear()
    await harness.callback(f"adm:req:{wd['id']}:ok", tg_id=ADMIN, username="owner")
    await harness.message("", tg_id=ADMIN, username="owner", photo=True)
    wd_after = await app.repo.request_get(wd["id"])
    check(wd_after is not None and wd_after["status"] == "done", "السحب اتنفذ بعد إثبات التحويل")
    check(any("تم تنفيذ التحويل" in text for text in session.texts("SendPhoto")), "العميل اتبعتله صورة الإثبات")

    # ------------------------------------------------------------- الدعم
    session.clear()
    await harness.callback("menu:support")
    await harness.message("محتاج مساعدة في الشحن")
    check(any("رسالة دعم جديدة" in text for text in session.texts("SendMessage")), "رسالة الدعم وصلت للأدمن")
    session.clear()
    await harness.callback(f"adm:reply:{CUSTOMER}", tg_id=ADMIN, username="owner")
    await harness.message("تم الرد عليك", tg_id=ADMIN, username="owner")
    check(any("تم الرد عليك" in text for text in session.texts("SendMessage")), "رد الأدمن وصل للعميل")

    # ------------------------------------------------ رد جاهز بضغطة
    session.clear()
    canned = await app.repo.canned_all()
    await harness.callback(f"adm:csend:{CUSTOMER}:{canned[0]['id']}", tg_id=ADMIN, username="owner")
    check(any(canned[0]["body"] in text for text in session.texts("SendMessage")), "الرد الجاهز اتبعت بضغطة")

    # ------------------------------------------------------------ البحث
    session.clear()
    await harness.callback("adm:search", tg_id=ADMIN, username="owner")
    await harness.message(ref, tg_id=ADMIN, username="owner")
    check(any(ref in text for text in session.texts("SendMessage")), "البحث برقم الطلب رجع نتيجة")

    # ------------------------------------------------------- الإحصائيات
    session.clear()
    await harness.callback("adm:stats", tg_id=ADMIN, username="owner")
    stats_text = (session.last("EditMessageText") or {}).get("text") or ""
    check("إحصائيات" in stats_text and "العملاء" in stats_text.replace("عدد العملاء", "العملاء"), "الإحصائيات اتحسبت")

    # ---------------------------------------------------- الصورة المكررة
    session.clear()
    await harness.callback("menu:topup")
    await harness.callback("tu:plat:1")
    await harness.message("01012345678")
    await harness.callback("tu:acc:ok")
    await harness.message("100")
    await harness.callback("tu:ok")
    await harness.callback("tu:method:vodafone_cash")
    await harness.message("", photo=True)
    latest = (await app.repo.requests_for_user(CUSTOMER))[0]
    check(bool(latest.get("duplicate_of")), "الصورة المكررة اتعلّمت في الطلب")
    check(any("قبل كده" in t for t in session.texts("SendMessage")), "الأدمن اتنبه للصورة المكررة")

    # ------------------------------------------------------------ اللغة
    session.clear()
    await harness.callback("lang:en")
    check(any("Main menu" in text for text in session.texts("EditMessageText")), "التبديل للإنجليزي شغال")
    await harness.callback("lang:ar")

    # ----------------------------------------------------- التصدير CSV
    from app.utils.export import build_csv, build_xlsx

    rows = await app.repo.requests_since()
    csv_bytes = build_csv(rows, {CUSTOMER: "tester"})
    check(csv_bytes.startswith(b"\xef\xbb\xbf") and ref.encode() in csv_bytes, "تصدير CSV شغال")
    check(build_xlsx(rows, {CUSTOMER: "tester"}) is not None, "تصدير Excel شغال")

    # --------------------------------------------- منع المحظورين وحد الطلبات
    await app.repo.user_set_ban(CUSTOMER, True)
    session.clear()
    await harness.message("مرحبا")
    check(any("موقوف" in text for text in session.texts("SendMessage")), "العميل المحظور اتمنع")
    await app.repo.user_set_ban(CUSTOMER, False)

    await app.repo.expire_overdue()
    app.settings._cache["max_pending_requests"] = "1"
    session.clear()
    await harness.callback("menu:topup")
    check(any("طلبات مفتوحة" in text for text in session.texts("EditMessageText")), "حد الطلبات المفتوحة شغال")

    # ------------------------------------------------ رفض طلب بسبب مكتوب
    app.settings._cache["max_pending_requests"] = "3"
    session.clear()
    await harness.callback("menu:topup")
    await harness.callback("tu:plat:2")
    await harness.message("01111111111")
    await harness.callback("tu:acc:ok")
    await harness.message("150")
    await harness.callback("tu:ok")
    await harness.callback("tu:method:instapay")
    await harness.message("", photo=True)
    pending = [r for r in await app.repo.requests_for_user(CUSTOMER) if r["status"] == "pending"][0]
    session.clear()
    await harness.callback(f"adm:req:{pending['id']}:no", tg_id=ADMIN, username="owner")
    await harness.message("الصورة مش واضحة", tg_id=ADMIN, username="owner")
    rejected = await app.repo.request_get(pending["id"])
    check(rejected is not None and rejected["status"] == "rejected", "الأدمن رفض الطلب")
    check(any("الصورة مش واضحة" in text for text in session.texts("SendMessage")), "سبب الرفض وصل للعميل")

    # ------------------------------------------------ رفض بسبب جاهز
    session.clear()
    await harness.callback(f"adm:reason:{rejected['id']}:0", tg_id=ADMIN, username="owner")
    check("🔒" not in (session.last("AnswerCallbackQuery") or {}).get("text", ""), "أزرار الرفض الجاهز شغالة للأدمن")

    # ------------------------------------------------ تعديل الحدود
    session.clear()
    await harness.callback("adm:set:min_topup", tg_id=ADMIN, username="owner")
    await harness.message("500", tg_id=ADMIN, username="owner")
    check(app.settings.get_str("min_topup") == "500", "الأدمن عدّل أقل مبلغ شحن")
    session.clear()
    await harness.callback("menu:prices")
    check("500" in ((session.last("EditMessageText") or {}).get("text") or ""), "صفحة الأسعار اتحدثت من الإعدادات")

    # ------------------------------------------------ إضافة منصة
    session.clear()
    await harness.callback("adm:plat:add", tg_id=ADMIN, username="owner")
    await harness.message("منصة تجريبية", tg_id=ADMIN, username="owner")
    names = [p["name_ar"] for p in await app.repo.platforms(active_only=False)]
    check("منصة تجريبية" in names, "الأدمن أضاف منصة جديدة")

    # ------------------------------------------------ طرق الدفع
    session.clear()
    await harness.callback("adm:methods", tg_id=ADMIN, username="owner")
    await harness.callback("adm:method:1", tg_id=ADMIN, username="owner")
    methods = await app.repo.methods(active_only=False)
    check(any(not m["is_active"] for m in methods), "الأدمن وقف طريقة دفع")
    await harness.callback("adm:method:1", tg_id=ADMIN, username="owner")

    # ------------------------------------------------ برودكاست
    session.clear()
    await harness.callback("adm:bcast", tg_id=ADMIN, username="owner")
    await harness.message("عرض جديد النهارده", tg_id=ADMIN, username="owner")
    await harness.callback("adm:bcast:all", tg_id=ADMIN, username="owner")
    check("2" in str(session.last("EditMessageText")), "البرودكاست بيعرض عدد المستلمين قبل التأكيد")
    session.clear()
    await harness.callback("adm:bcast:go", tg_id=ADMIN, username="owner")
    check(any("عرض جديد النهارده" in text for text in session.texts("SendMessage")), "البرودكاست اتبعت بعد التأكيد")

    # ------------------------------------------------ نص واجهة مخصص
    session.clear()
    await harness.callback("adm:txt:custom", tg_id=ADMIN, username="owner")
    await harness.message("btn_topup", tg_id=ADMIN, username="owner")
    await harness.message("شحن فوري", tg_id=ADMIN, username="owner")
    session.clear()
    await harness.callback("menu:main")
    check("شحن فوري" in str(session.last("EditMessageText")), "تعديل نص واجهة من اللوحة شغال")

    # ------------------------------------------------ لينك الدعوة
    session.clear()
    await harness.callback("menu:referral")
    check("start=ref_" in str(session.last("EditMessageText")), "لينك الدعوة الشخصي ظهر")

    friend = 333333333
    session.clear()
    await harness.feed(
        {
            "message": {
                "message_id": 900,
                "date": int(datetime.now(timezone.utc).timestamp()),
                "chat": {"id": friend, "type": "private"},
                "from": {"id": friend, "is_bot": False, "first_name": "Friend", "username": "friend"},
                "text": f"/start ref_{CUSTOMER}",
                "entities": [{"type": "bot_command", "offset": 0, "length": 6}],
            }
        }
    )
    friend_row = await app.repo.user_get(friend)
    check(friend_row is not None and friend_row["referred_by"] == CUSTOMER, "الدعوة اتسجلت للصاحب")

    # ------------------------------------------------ انتهاء المهلة
    expired = await app.repo.request_create(
        {
            "user_id": CUSTOMER,
            "kind": "topup",
            "account": "01000000000",
            "amount": 60,
            "total": 60,
            "status": "awaiting_payment",
            "expires_at": "2020-01-01T00:00:00",
        }
    )
    await app.repo.expire_overdue()
    expired_after = await app.repo.request_get(expired["id"])
    check(expired_after is not None and expired_after["status"] == "expired", "الطلب اللي عدت مهلته بقى منتهي المهلة")

    # ---------------------------------------- بونص الدعوة بعد أول شحن
    session.clear()
    await harness.callback("menu:topup", tg_id=friend, username="friend")
    await harness.callback("tu:plat:1", tg_id=friend, username="friend")
    await harness.message("01112223334", tg_id=friend, username="friend")
    await harness.callback("tu:acc:ok", tg_id=friend, username="friend")
    await harness.message("600", tg_id=friend, username="friend")
    await harness.callback("tu:ok", tg_id=friend, username="friend")
    await harness.callback("tu:method:vodafone_cash", tg_id=friend, username="friend")
    await harness.message("", tg_id=friend, username="friend", photo=True)
    friend_requests = await app.repo.requests_for_user(friend)
    check(len(friend_requests) == 1, "صاحب الدعوة عمل طلب شحن")
    session.clear()
    await harness.callback(f"adm:req:{friend_requests[0]['id']}:ok", tg_id=ADMIN, username="owner")
    count, total = await app.repo.referral_stats(CUSTOMER)
    check(count == 1 and total > 0, "بونص الدعوة اتحسب للطرفين بعد أول شحن")
    friend_row = await app.repo.user_get(friend)
    check(friend_row is not None and friend_row["referral_rewarded"] == 1, "البونص مبيتحسبش مرتين")

    # ---------------------------------------- جاهزية مسار PostgreSQL
    from app.database import schema
    from app.database.core import Database as DbClass

    pg = DbClass("postgresql://user:pass@localhost:5432/fastpay")
    check(pg.is_postgres and pg.dialect == schema.POSTGRES, "التعرف على DATABASE_URL بتاع PostgreSQL")
    check(pg._adapt("SELECT ? , ?", (1, 2)) == "SELECT $1 , $2", "تحويل الـ placeholders لـ PostgreSQL")
    pg_sql = "\n".join(schema.statements(schema.POSTGRES))
    check("SERIAL PRIMARY KEY" in pg_sql and "{ID}" not in pg_sql, "مخطط PostgreSQL جاهز من غير أي placeholder")
    check("money_log_append_only" in pg_sql, "قفل سجل الفلوس موجود في PostgreSQL كمان")
    lite_sql = "\n".join(schema.statements(schema.SQLITE))
    check("AUTOINCREMENT" in lite_sql and "money_log_no_update" in lite_sql, "مخطط SQLite كامل")

    await app.shutdown()
    print(f"\n🎉 كل الاختبارات نجحت ({len(PASSED)})")
    return 0


if __name__ == "__main__":
    import os
    import traceback

    code = 0
    try:
        code = asyncio.run(main())
    except AssertionError as exc:
        print(exc)
        code = 1
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        code = 1
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)
