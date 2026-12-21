"""راوتر الأدمن - محمي بفلتر بيتأكد من قاعدة البيانات إن المستخدم أدمن."""
from __future__ import annotations

from aiogram import Router

from app.admin import manage, panel, support, tools
from app.utils.guard import IsAdmin

router = Router(name="admin")
router.include_router(panel.router)
router.include_router(manage.router)
router.include_router(tools.router)
router.include_router(support.router)

# الفلتر بيتطبق على كل راوتر فرعي (aiogram مابيورّثش الفلاتر للأبناء)
for sub_router in router.sub_routers:
    sub_router.message.filter(IsAdmin())
    sub_router.callback_query.filter(IsAdmin())
