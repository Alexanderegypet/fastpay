"""اختبار وضع الـ webhook من غير تليجرام: /healthz + رفض السر الغلط + معالجة update حقيقي.

    python tests/webhook_test.py
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from aiohttp import ClientSession, web  # noqa: E402
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application  # noqa: E402

import smoke_test as st  # noqa: E402

SECRET = "0123456789abcdefsecret"
PORT = 8099


async def main() -> int:
    db_path = Path("/tmp/fastpay-webhook.db")
    for suffix in ("", "-wal", "-shm"):
        Path(str(db_path) + suffix).unlink(missing_ok=True)

    cfg = st.build_config(db_path)
    app = st.App(cfg)
    await app.setup(strict=False)
    app.bot.session = st.FakeSession()

    webapp = web.Application()
    webapp.router.add_get("/healthz", lambda _: web.Response(text="ok"))
    SimpleRequestHandler(dispatcher=app.dp, bot=app.bot, secret_token=SECRET).register(webapp, path="/webhook")
    setup_application(webapp, app.dp, bot=app.bot)

    runner = web.AppRunner(webapp)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", PORT)
    await site.start()

    try:
        async with ClientSession() as client:
            health = await client.get(f"http://127.0.0.1:{PORT}/healthz")
            st.check(health.status == 200, "مسار الصحة /healthz بيرد 200")

            bad = await client.post(
                f"http://127.0.0.1:{PORT}/webhook",
                json={"update_id": 1},
                headers={"X-Telegram-Bot-Api-Secret-Token": "wrong"},
            )
            st.check(bad.status == 401, "الويبهوك بيرفض أي طلب بالسر الغلط (401)")

            payload = {
                "update_id": 2,
                "message": {
                    "message_id": 1,
                    "date": 1700000000,
                    "chat": {"id": 444555, "type": "private"},
                    "from": {"id": 444555, "is_bot": False, "first_name": "Webhook", "username": "wh"},
                    "text": "/start",
                },
            }
            good = await client.post(
                f"http://127.0.0.1:{PORT}/webhook",
                json=payload,
                headers={"X-Telegram-Bot-Api-Secret-Token": SECRET},
            )
            st.check(good.status == 200, "الويبهوك بيقبل update بالسر الصح")

        await asyncio.sleep(0.5)
        user = await app.repo.user_get(444555)
        st.check(user is not None, "العميل اتسجل من خلال الويبهوك")
        st.check(bool(app.bot.session.texts("SendMessage")), "البوت رد على /start عبر الويبهوك")
    finally:
        await runner.cleanup()
        await app.shutdown()

    print(f"\n🎉 الويبهوك شغال ({len(st.PASSED)} فحص)")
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
    os._exit(code)
