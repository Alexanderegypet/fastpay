"""كل نصوص البوت بالعربي المصري - أي تعديل هنا يظهر فورًا."""
from __future__ import annotations

AR: dict[str, str] = {
    # ---------- عام ----------
    "brand": "⚡ <b>فاست باي | FastPay</b>",
    "welcome": (
        "أهلاً بيك في <b>فاست باي</b> ⚡\n"
        "شحن وسحب رصيد المحافظ والكروت في دقايق.\n\n"
        "اختار من القائمة 👇"
    ),
    "menu_title": "🏠 <b>القائمة الرئيسية</b>",
    "btn_topup": "⚡ شحن رصيد",
    "btn_withdraw": "💸 سحب رصيد",
    "btn_orders": "📋 طلباتي",
    "btn_prices": "💰 الأسعار والحدود",
    "btn_offers": "🎁 العروض والبونص",
    "btn_referral": "🤝 ادعُ صديق واكسب",
    "btn_support": "🛠 الدعم الفني",
    "btn_faq": "❓ الأسئلة الشائعة",
    "btn_language": "🌐 تغيير اللغة",
    "btn_back": "🔙 رجوع",
    "btn_cancel": "❌ إلغاء",
    "btn_main_menu": "🏠 القائمة الرئيسية",
    "btn_confirm": "✅ تأكيد",
    "btn_edit": "✏️ تعديل",
    "btn_retry": "🔄 حاول تاني",
    "btn_send": "📤 إرسال",
    "btn_skip": "تخطي ➡️",
    "btn_yes": "أيوه صح",
    "btn_no": "لأ",
    "cancelled": "تم الإلغاء ✅\nاختار من القائمة لو حبيت تبدأ تاني.",
    "lang_title": "🌐 اختار اللغة:",
    "lang_changed": "تم تغيير اللغة ✅",
    "lang_ar": "العربية",
    "lang_en": "English",
    "error_generic": "حصلت مشكلة مؤقتة 😅\nجرّب تاني، ولو كملت كلم الدعم: {support}",
    "banned_msg": "حسابك موقوف مؤقتًا 🚫\nللاستفسار كلم الدعم: {support}",
    "unknown_input": "مش فاهم الرسالة دي 🤔\nاختار من الأزرار اللي تحت.",
    "main_menu_hint": "اختار من الأزرار 👇",
    "lbl_amount": "المبلغ",
    "lbl_fee": "الرسوم",
    "lbl_bonus": "البونص",
    "lbl_total": "الإجمالي المطلوب",
    "lbl_net": "الصافي",
    "lbl_ref": "رقم الطلب",
    "lbl_method": "طريقة الدفع",
    "lbl_platform": "المنصة",
    "lbl_account": "الحساب",
    "lbl_date": "التاريخ",
    "lbl_status": "الحالة",
    "lbl_reason": "السبب",
    "lbl_deadline": "آخر ميعاد",
    "kind_topup": "شحن",
    "kind_withdraw": "سحب",
    # ---------- شحن ----------
    "tu_title": "⚡ <b>شحن رصيد</b>",
    "choose_platform": "اختار المنصة:",
    "tu_account_ask": (
        "ابعت <b>رقم الحساب</b> أو الـ <b>ID</b> بتاع {platform}.\n"
        "أرقام إنجليزي بس (من {min_len} لـ {max_len} رقم)."
    ),
    "account_invalid": (
        "الرقم مش مظبوط ❌\n"
        "لازم أرقام إنجليزي بس، من {min_len} لـ {max_len} رقم. ابعت تاني."
    ),
    "account_confirm": "الرقم اللي بعته:\n<b>{account}</b>\n\nراجعه كويس، صح كده؟",
    "tu_amount_ask": "اكتب المبلغ اللي عايز تشحنه بالجنيه.\nمن <b>{min}</b> لـ <b>{max}</b> ج.م.",
    "amount_invalid": "المبلغ مش مقبول ❌\nلازم يكون من {min} لـ {max} ج.م، أرقام بس.",
    "tu_summary": (
        "<b>ملخص الطلب</b>\n\n"
        "المنصة: {platform}\n"
        "الحساب: <code>{account}</code>\n"
        "المبلغ: {amount}\n"
        "الرسوم: {fee}\n"
        "البونص: {bonus}\n"
        "<b>هتدفع: {total}</b>\n"
        "هيوصلك: <b>{credited}</b>\n\n"
        "نكمل؟"
    ),
    "choose_method": "اختار طريقة الدفع:",
    "tu_pay_info": (
        "<b>تمام، باقي التحويل ✅</b>\n\n"
        "حوّل <b>{total}</b> على:\n"
        "{method}: <code>{number}</code>\n"
        "{holder}\n\n"
        "رقم الطلب: <code>{ref}</code>\n"
        "عندك <b>{minutes} دقيقة</b> (لحد {deadline}).\n\n"
        "بعد التحويل ابعت <b>صورة إثبات التحويل</b> هنا 📸"
    ),
    "tu_proof_ask": (
        "ابعت صورة إثبات التحويل 📸\n"
        "صور بس، أقصى حجم {max_mb} ميجا.\n"
        "عندك لحد {deadline}."
    ),
    "proof_not_image": "ده مش صورة ❌\nابعت صورة الشاشة بتاعت التحويل (صور بس).",
    "proof_too_big": "الصورة كبيرة أوي ❌\nأقصى حجم {max_mb} ميجا، جرّب صورة أصغر.",
    "proof_failed": "مقدرتش أستلم الصورة 😅\nابعت تاني لو سمحت.",
    "tu_created": (
        "<b>تم استلام طلبك ✅</b>\n\n"
        "رقم الطلب: <code>{ref}</code>\n"
        "المنصة: {platform}\n"
        "الحساب: <code>{account}</code>\n"
        "المبلغ: {amount}\n"
        "هتدفع: {total}\n\n"
        "طلبك <b>قيد المراجعة</b> وهنبلغك أول ما يتنفذ ⏳"
    ),
    "limit_pending": (
        "عندك {count} طلبات مفتوحة بالفعل ⏳\n"
        "استنى ما يتنفذوا الأول، أو كلم الدعم: {support}"
    ),
    "tu_expired": "مهلة الدفع خلصت ⏳\nلو لسه عايز تشحن، ابدأ طلب جديد.",
    "tu_done_customer": (
        "<b>تم شحن رصيدك ✅</b>\n\n"
        "المبلغ: {amount}\n"
        "المنصة: {platform}\n"
        "الحساب: <code>{account}</code>\n"
        "رقم الطلب: <code>{ref}</code>\n\n"
        "شكرًا ليك ⚡"
    ),
    "req_rejected_customer": (
        "<b>طلبك اترفض ❌</b>\n\n"
        "رقم الطلب: <code>{ref}</code>\n"
        "السبب: {reason}\n\n"
        "لو عندك استفسار كلم الدعم: {support}"
    ),
    # ---------- سحب ----------
    "wd_title": "💸 <b>سحب رصيد</b>",
    "wd_account_ask": (
        "ابعت <b>رقم المحفظة</b> اللي عايز تستلم عليها من {platform}.\n"
        "أرقام إنجليزي بس (من {min_len} لـ {max_len} رقم)."
    ),
    "wd_amount_ask": "اكتب المبلغ اللي عايز تسحبه.\nمن <b>{min}</b> لـ <b>{max}</b> ج.م.",
    "wd_summary": (
        "<b>ملخص طلب السحب</b>\n\n"
        "المنصة: {platform}\n"
        "الحساب: <code>{account}</code>\n"
        "المبلغ: {amount}\n"
        "الرسوم: {fee}\n"
        "<b>هتستلم: {net}</b>\n"
        "طريقة الاستلام: {method}\n\n"
        "تأكيد؟"
    ),
    "wd_created": (
        "<b>تم إنشاء طلب السحب ✅</b>\n\n"
        "رقم الطلب: <code>{ref}</code>\n"
        "هتستلم: <b>{net}</b> على <code>{account}</code>\n\n"
        "طلبك <b>قيد المراجعة</b> ⏳"
    ),
    "wd_done_customer": (
        "<b>تم تنفيذ التحويل ✅</b>\n\n"
        "المبلغ: {net}\n"
        "على: <code>{account}</code>\n"
        "رقم الطلب: <code>{ref}</code>\n\n"
        "إثبات التحويل فوق 👆"
    ),
    # ---------- طلباتي ----------
    "orders_title": "📋 <b>طلباتي</b>",
    "orders_empty": "مفيش طلبات لحد دلوقتي.\nابدأ بشحن رصيد ⚡",
    "order_not_found": "الطلب مش موجود.",
    "order_detail": (
        "<b>تفاصيل الطلب</b>\n\n"
        "رقم الطلب: <code>{ref}</code>\n"
        "النوع: {kind}\n"
        "المنصة: {platform}\n"
        "الحساب: <code>{account}</code>\n"
        "المبلغ: {amount}\n"
        "الرسوم: {fee}\n"
        "{extra}"
        "الحالة: {status}\n"
        "التاريخ: {date}\n"
        "{reason}"
    ),
    "st_pending": "قيد المراجعة",
    "st_done": "تم التنفيذ",
    "st_rejected": "مرفوض",
    "st_expired": "منتهي المهلة",
    # ---------- صفحات ----------
    "prices_title": "💰 <b>الأسعار والحدود</b>",
    "prices_body": (
        "⚡ <b>شحن الرصيد</b>\n"
        "• من {min_topup} لـ {max_topup} ج.م\n"
        "• الرسوم: {fee_topup}\n"
        "• البونص: {bonus_topup}\n\n"
        "💸 <b>سحب الرصيد</b>\n"
        "• من {min_withdraw} لـ {max_withdraw} ج.م\n"
        "• الرسوم: {fee_withdraw}\n\n"
        "⏱ التنفيذ: من 5 لـ 30 دقيقة في أوقات العمل."
    ),
    "offers_title": "🎁 <b>العروض والبونص</b>",
    "faq_title": "❓ <b>الأسئلة الشائعة</b>",
    "support_title": "🛠 <b>الدعم الفني</b>",
    "support_ask": "اكتب رسالتك وهنوصلها للدعم، والرد هيجيلك هنا 👇",
    "support_sent": "وصلت رسالتك للدعم ✅\nهنرد عليك في نفس المحادثة.",
    "support_reply": "📩 <b>رد الدعم الفني:</b>\n\n{text}",
    "support_admin_new": (
        "📩 <b>رسالة دعم جديدة</b>\n\n"
        "العميل: {name}\n"
        "اليوزر: {username}\n"
        "الآي دي: <code>{tg_id}</code>\n\n"
        "{text}"
    ),
    # ---------- الدعوات ----------
    "ref_title": "🤝 <b>ادعُ صديق واكسب</b>",
    "ref_body": (
        "لينك الدعوة بتاعك:\n<code>{link}</code>\n\n"
        "عدد اللي دعوتهم: <b>{count}</b>\n"
        "إجمالي البونص: <b>{total}</b>\n\n"
        "كل صاحب يعمل أول شحن ناجح، انت وهو تاخدوا <b>{bonus}</b> 🎁"
    ),
    "ref_share": "📤 شارك اللينك",
    "ref_new_invite": "🎉 حد دخل من لينكك!\nهتاخد {bonus} أول ما يعمل أول شحن ناجح.",
    "ref_bonus_earned": "🎁 مبروك! صاحبك عمل أول شحن، واتضاف ليك بونص {bonus}.",
    "ref_bonus_invited": "🎁 مبروك! أول شحن ليك نجح، واتضاف ليك بونص {bonus}.",
    # ---------- أدمن ----------
    "adm_no_access": "الأمر ده للأدمن بس 🔒",
    "adm_menu": "🛠 <b>لوحة الأدمن</b>\n\nاختار:",
    "adm_pending_title": "📥 <b>طلبات قيد المراجعة</b> ({count})",
    "adm_pending_empty": "مفيش طلبات قيد المراجعة ✅",
    "adm_req_card": (
        "<b>{kind} • {status}</b>\n\n"
        "رقم الطلب: <code>{ref}</code>\n"
        "العميل: {name} {username} • <code>{tg_id}</code>\n"
        "المنصة: {platform}\n"
        "الحساب: <code>{account}</code>\n"
        "المبلغ: {amount}\n"
        "الرسوم: {fee}\n"
        "{extra}"
        "الطريقة: {method}\n"
        "التاريخ: {date}\n"
        "{dup}"
    ),
    "adm_dup_flag": "\n⚠️ <b>تنبيه:</b> الصورة دي اتبعتت قبل كده في طلب <code>{ref}</code>",
    "adm_confirmed": "تم التأكيد ✅ وتم إبلاغ العميل.",
    "adm_reject_ask": "اكتب سبب الرفض (هيوصل للعميل):",
    "adm_reject_quick": "أو اختار سبب جاهز:",
    "adm_customer_msg_ask": "اكتب الرسالة اللي تتبعت للعميل:",
    "adm_msg_sent": "تم إرسال الرسالة للعميل ✅",
    "adm_user_not_found": "مفيش عميل بالبيانات دي ❌",
    "adm_ask_proof": "ابعت صورة إثبات التحويل للعميل 📸",
    "adm_req_already": "الطلب ده اتعالج خلاص ({status})",
    "adm_stats": (
        "📊 <b>إحصائيات</b>\n\n"
        "طلبات النهارده: <b>{today}</b>\n"
        "طلبات الشهر: <b>{month}</b>\n\n"
        "إجمالي الشحن المنفذ: <b>{total_topup}</b>\n"
        "إجمالي السحب المنفذ: <b>{total_withdraw}</b>\n\n"
        "عدد العملاء: <b>{customers}</b>\n"
        "أكتر منصة: <b>{top_platform}</b>\n"
        "أكتر طريقة دفع: <b>{top_method}</b>\n"
        "قيد المراجعة دلوقتي: <b>{pending}</b>"
    ),
    "adm_platforms_title": "🧩 <b>المنصات</b>\n(دوس على المنصة لتشغيلها أو إيقافها)",
    "adm_platform_add": "➕ إضافة منصة",
    "adm_platform_name_ask": "ابعت اسم المنصة (عربي):",
    "adm_platform_added": "تمت إضافة المنصة ✅",
    "adm_accounts_title": "🏦 <b>أرقام الاستقبال</b>\n(دوس على الرقم لحذفه)",
    "adm_account_add": "➕ إضافة رقم",
    "adm_account_method_ask": "الرقم ده تابع لأي طريقة دفع؟",
    "adm_account_number_ask": "ابعت الرقم أو الآي دي:",
    "adm_account_holder_ask": "ابعت اسم صاحب الحساب:",
    "adm_account_added": "تم حفظ الرقم ✅",
    "adm_settings_title": "⚙️ <b>الحدود والرسوم</b>",
    "adm_setting_ask": "ابعت القيمة الجديدة لـ <b>{label}</b>\n(القيمة الحالية: {current})",
    "adm_setting_saved": "تم الحفظ ✅",
    "adm_setting_invalid": "القيمة مش صح ❌ لازم رقم.",
    "adm_texts_title": "📝 <b>النصوص</b>",
    "adm_text_ask": "ابعت النص الجديد لـ <b>{label}</b>:",
    "adm_search_ask": "ابعت رقم الطلب أو رقم الحساب أو يوزر التليجرام:",
    "adm_search_none": "مفيش نتائج ❌",
    "adm_search_user": (
        "👤 {name} {username}\n"
        "الآي دي: <code>{tg_id}</code>\n"
        "طلبات: {count}\n"
        "محظور: {banned}"
    ),
    "adm_ban_ask": "ابعت آي دي أو يوزر العميل اللي عايز تحظره أو تفك الحظر:",
    "adm_ban_done": "تم حظر <code>{tg_id}</code> 🚫",
    "adm_unban_done": "تم فك الحظر عن <code>{tg_id}</code> ✅",
    "adm_broadcast_text": "ابعت نص الرسالة اللي هتتبعت:",
    "adm_broadcast_segment": "تبعت لكل مين؟",
    "adm_seg_all": "الكل",
    "adm_seg_active": "نشطين آخر 7 أيام",
    "adm_seg_pending": "عندهم طلبات مفتوحة",
    "adm_seg_topup": "عملوا شحن قبل كده",
    "adm_broadcast_confirm": "هتتبعت لـ <b>{count}</b> عميل:\n\n{text}\n\nمتأكد؟",
    "adm_broadcast_done": "تم الإرسال ✅\nوصلت: {sent}\nفشلت: {failed}",
    "adm_export_title": "📤 <b>تصدير الطلبات</b>",
    "adm_export_ask": "اختار الفترة والصيغة:",
    "adm_export_empty": "مفيش طلبات في الفترة دي.",
    "adm_canned_title": "⚡ <b>ردود جاهزة</b>\n(دوس على الرد لحذفه)",
    "adm_canned_add": "➕ إضافة رد",
    "adm_canned_ask": "ابعت نص الرد الجاهز:",
    "adm_canned_added": "تمت الإضافة ✅",
    "adm_backup_done": "تم عمل نسخة احتياطية ✅\n<code>{path}</code>",
    "adm_backup_failed": "النسخ الاحتياطي مش شغال غير مع SQLite 😅",
    # ---------- أزرار لوحة الأدمن ----------
    "adm_btn_pending": "📥 طلبات قيد المراجعة",
    "adm_btn_stats": "📊 إحصائيات",
    "adm_btn_platforms": "🧩 المنصات",
    "adm_btn_accounts": "🏦 أرقام الاستقبال",
    "adm_btn_settings": "⚙️ الحدود والرسوم",
    "adm_btn_texts": "📝 النصوص",
    "adm_btn_search": "🔍 بحث",
    "adm_btn_ban": "🚫 حظر / فك حظر",
    "adm_btn_broadcast": "📣 برودكاست",
    "adm_btn_export": "📤 تصدير الطلبات",
    "adm_btn_canned": "⚡ ردود جاهزة",
    "adm_btn_backup": "💾 نسخة احتياطية",
    "adm_btn_confirm": "✅ تأكيد",
    "adm_btn_reject": "❌ رفض",
    "adm_btn_msg": "✉️ رسالة للعميل",
    "adm_btn_proof": "📸 إثبات التحويل",
    "adm_btn_done": "✅ تم التحويل",
}
