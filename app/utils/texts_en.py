"""English translation of every bot text. Keys must match texts_ar.py exactly."""
from __future__ import annotations

EN: dict[str, str] = {
    # ---------- general ----------
    "brand": "⚡ <b>FastPay</b>",
    "welcome": (
        "Welcome to <b>FastPay</b> ⚡\n"
        "Top up and withdraw wallet and card balances in minutes.\n\n"
        "Pick an option below 👇"
    ),
    "menu_title": "🏠 <b>Main menu</b>",
    "btn_topup": "⚡ Top up",
    "btn_withdraw": "💸 Withdraw",
    "btn_orders": "📋 My requests",
    "btn_prices": "💰 Prices & limits",
    "btn_offers": "🎁 Offers & bonus",
    "btn_referral": "🤝 Invite & earn",
    "btn_support": "🛠 Support",
    "btn_faq": "❓ FAQ",
    "btn_language": "🌐 Change language",
    "btn_back": "🔙 Back",
    "btn_cancel": "❌ Cancel",
    "btn_main_menu": "🏠 Main menu",
    "btn_confirm": "✅ Confirm",
    "btn_edit": "✏️ Edit",
    "btn_retry": "🔄 Try again",
    "btn_send": "📤 Send",
    "btn_skip": "Skip ➡️",
    "btn_yes": "Yes, correct",
    "btn_no": "No",
    "cancelled": "Cancelled ✅\nPick an option from the menu to start again.",
    "lang_title": "🌐 Choose your language:",
    "lang_changed": "Language updated ✅",
    "lang_ar": "العربية",
    "lang_en": "English",
    "error_generic": "Something went wrong 😅\nPlease try again, and if it keeps happening contact support: {support}",
    "banned_msg": "Your account is suspended 🚫\nContact support for help: {support}",
    "unknown_input": "I didn't get that 🤔\nUse the buttons below.",
    "main_menu_hint": "Pick an option below 👇",
    "lbl_amount": "Amount",
    "lbl_fee": "Fee",
    "lbl_bonus": "Bonus",
    "lbl_total": "Total to pay",
    "lbl_net": "You receive",
    "lbl_ref": "Reference",
    "lbl_method": "Payment method",
    "lbl_platform": "Platform",
    "lbl_account": "Account",
    "lbl_date": "Date",
    "lbl_status": "Status",
    "lbl_reason": "Reason",
    "lbl_deadline": "Deadline",
    "kind_topup": "Top-up",
    "kind_withdraw": "Withdrawal",
    # ---------- top-up ----------
    "tu_title": "⚡ <b>Top up</b>",
    "choose_platform": "Choose the platform:",
    "tu_account_ask": (
        "Send the <b>account number</b> or <b>ID</b> for {platform}.\n"
        "Digits only ({min_len} to {max_len} digits)."
    ),
    "account_invalid": (
        "That number doesn't look right ❌\n"
        "Digits only, {min_len} to {max_len} digits. Please send it again."
    ),
    "account_confirm": "You entered:\n<b>{account}</b>\n\nIs that correct?",
    "tu_amount_ask": "Enter the top-up amount in EGP.\nBetween <b>{min}</b> and <b>{max}</b> EGP.",
    "amount_invalid": "That amount isn't accepted ❌\nIt must be between {min} and {max} EGP, digits only.",
    "tu_summary": (
        "<b>Request summary</b>\n\n"
        "Platform: {platform}\n"
        "Account: <code>{account}</code>\n"
        "Amount: {amount}\n"
        "Fee: {fee}\n"
        "Bonus: {bonus}\n"
        "<b>You pay: {total}</b>\n"
        "You get: <b>{credited}</b>\n\n"
        "Continue?"
    ),
    "choose_method": "Choose the payment method:",
    "tu_pay_info": (
        "<b>Almost done ✅</b>\n\n"
        "Transfer <b>{total}</b> to:\n"
        "{method}: <code>{number}</code>\n"
        "{holder}\n\n"
        "Reference: <code>{ref}</code>\n"
        "You have <b>{minutes} minutes</b> (until {deadline}).\n\n"
        "After paying, send a <b>screenshot of the transfer</b> here 📸"
    ),
    "tu_proof_ask": (
        "Send the payment screenshot 📸\n"
        "Images only, max {max_mb} MB.\n"
        "You have until {deadline}."
    ),
    "proof_not_image": "That's not an image ❌\nPlease send a screenshot of the transfer (images only).",
    "proof_too_big": "The image is too large ❌\nMax {max_mb} MB, try a smaller one.",
    "proof_failed": "I couldn't receive that image 😅\nPlease send it again.",
    "tu_created": (
        "<b>Request received ✅</b>\n\n"
        "Reference: <code>{ref}</code>\n"
        "Platform: {platform}\n"
        "Account: <code>{account}</code>\n"
        "Amount: {amount}\n"
        "You pay: {total}\n\n"
        "Your request is <b>under review</b>. We'll message you as soon as it's done ⏳"
    ),
    "limit_pending": (
        "You already have {count} open requests ⏳\n"
        "Please wait for them to finish, or contact support: {support}"
    ),
    "tu_expired": "The payment window has expired ⏳\nStart a new request if you still want to top up.",
    "tu_done_customer": (
        "<b>Top-up completed ✅</b>\n\n"
        "Amount: {amount}\n"
        "Platform: {platform}\n"
        "Account: <code>{account}</code>\n"
        "Reference: <code>{ref}</code>\n\n"
        "Thank you ⚡"
    ),
    "req_rejected_customer": (
        "<b>Your request was rejected ❌</b>\n\n"
        "Reference: <code>{ref}</code>\n"
        "Reason: {reason}\n\n"
        "If you have questions contact support: {support}"
    ),
    # ---------- withdrawal ----------
    "wd_title": "💸 <b>Withdraw</b>",
    "wd_account_ask": (
        "Send the <b>wallet number</b> you want to receive on for {platform}.\n"
        "Digits only ({min_len} to {max_len} digits)."
    ),
    "wd_amount_ask": "Enter the amount you want to withdraw.\nBetween <b>{min}</b> and <b>{max}</b> EGP.",
    "wd_summary": (
        "<b>Withdrawal summary</b>\n\n"
        "Platform: {platform}\n"
        "Account: <code>{account}</code>\n"
        "Amount: {amount}\n"
        "Fee: {fee}\n"
        "<b>You receive: {net}</b>\n"
        "Method: {method}\n\n"
        "Confirm?"
    ),
    "wd_created": (
        "<b>Withdrawal request created ✅</b>\n\n"
        "Reference: <code>{ref}</code>\n"
        "You receive: <b>{net}</b> on <code>{account}</code>\n\n"
        "Your request is <b>under review</b> ⏳"
    ),
    "wd_done_customer": (
        "<b>Transfer completed ✅</b>\n\n"
        "Amount: {net}\n"
        "To: <code>{account}</code>\n"
        "Reference: <code>{ref}</code>\n\n"
        "Proof of transfer is above 👆"
    ),
    # ---------- my requests ----------
    "orders_title": "📋 <b>My requests</b>",
    "orders_empty": "No requests yet.\nStart with a top-up ⚡",
    "order_not_found": "Request not found.",
    "order_detail": (
        "<b>Request details</b>\n\n"
        "Reference: <code>{ref}</code>\n"
        "Type: {kind}\n"
        "Platform: {platform}\n"
        "Account: <code>{account}</code>\n"
        "Amount: {amount}\n"
        "Fee: {fee}\n"
        "{extra}"
        "Status: {status}\n"
        "Date: {date}\n"
        "{reason}"
    ),
    "st_pending": "Under review",
    "st_done": "Completed",
    "st_rejected": "Rejected",
    "st_expired": "Timed out",
    # ---------- pages ----------
    "prices_title": "💰 <b>Prices & limits</b>",
    "prices_body": (
        "⚡ <b>Top-up</b>\n"
        "• {min_topup} to {max_topup} EGP\n"
        "• Fee: {fee_topup}\n"
        "• Bonus: {bonus_topup}\n\n"
        "💸 <b>Withdrawal</b>\n"
        "• {min_withdraw} to {max_withdraw} EGP\n"
        "• Fee: {fee_withdraw}\n\n"
        "⏱ Done in 5 to 30 minutes during working hours."
    ),
    "offers_title": "🎁 <b>Offers & bonus</b>",
    "faq_title": "❓ <b>FAQ</b>",
    "support_title": "🛠 <b>Support</b>",
    "support_ask": "Write your message and I'll pass it to support. The reply arrives here 👇",
    "support_sent": "Your message reached support ✅\nWe'll reply in this chat.",
    "support_reply": "📩 <b>Support reply:</b>\n\n{text}",
    "support_admin_new": (
        "📩 <b>New support message</b>\n\n"
        "Customer: {name}\n"
        "Username: {username}\n"
        "ID: <code>{tg_id}</code>\n\n"
        "{text}"
    ),
    # ---------- referral ----------
    "ref_title": "🤝 <b>Invite & earn</b>",
    "ref_body": (
        "Your invite link:\n<code>{link}</code>\n\n"
        "Friends invited: <b>{count}</b>\n"
        "Total bonus: <b>{total}</b>\n\n"
        "When a friend completes their first successful top-up, you both get <b>{bonus}</b> 🎁"
    ),
    "ref_share": "📤 Share the link",
    "ref_new_invite": "🎉 Someone joined with your link!\nYou get {bonus} once they complete their first top-up.",
    "ref_bonus_earned": "🎁 Your friend completed their first top-up. A bonus of {bonus} was added to you.",
    "ref_bonus_invited": "🎁 Your first top-up succeeded. A bonus of {bonus} was added to you.",
    # ---------- admin ----------
    "adm_no_access": "This command is for admins only 🔒",
    "adm_menu": "🛠 <b>Admin panel</b>\n\nChoose:",
    "adm_pending_title": "📥 <b>Requests under review</b> ({count})",
    "adm_pending_empty": "No requests under review ✅",
    "adm_req_card": (
        "<b>{kind} • {status}</b>\n\n"
        "Reference: <code>{ref}</code>\n"
        "Customer: {name} {username} • <code>{tg_id}</code>\n"
        "Platform: {platform}\n"
        "Account: <code>{account}</code>\n"
        "Amount: {amount}\n"
        "Fee: {fee}\n"
        "{extra}"
        "Method: {method}\n"
        "Date: {date}\n"
        "{dup}"
    ),
    "adm_dup_flag": "\n⚠️ <b>Warning:</b> this screenshot was used before in request <code>{ref}</code>",
    "adm_confirmed": "Confirmed ✅ The customer has been notified.",
    "adm_reject_ask": "Send the rejection reason (the customer sees it):",
    "adm_reject_quick": "Or pick a ready reason:",
    "adm_customer_msg_ask": "Send the message for the customer:",
    "adm_msg_sent": "Message sent to the customer ✅",
    "adm_user_not_found": "No customer matches that ❌",
    "adm_ask_proof": "Send the transfer proof screenshot for the customer 📸",
    "adm_req_already": "This request is already handled ({status})",
    "adm_stats": (
        "📊 <b>Statistics</b>\n\n"
        "Requests today: <b>{today}</b>\n"
        "Requests this month: <b>{month}</b>\n\n"
        "Completed top-ups: <b>{total_topup}</b>\n"
        "Completed withdrawals: <b>{total_withdraw}</b>\n\n"
        "Customers: <b>{customers}</b>\n"
        "Top platform: <b>{top_platform}</b>\n"
        "Top payment method: <b>{top_method}</b>\n"
        "Under review now: <b>{pending}</b>"
    ),
    "adm_platforms_title": "🧩 <b>Platforms</b>\n(tap a platform to enable or disable it)",
    "adm_platform_add": "➕ Add platform",
    "adm_platform_name_ask": "Send the platform name:",
    "adm_platform_added": "Platform added ✅",
    "adm_accounts_title": "🏦 <b>Receiving numbers</b>\n(tap a number to delete it)",
    "adm_account_add": "➕ Add number",
    "adm_account_method_ask": "Which payment method is this number for?",
    "adm_account_number_ask": "Send the number or ID:",
    "adm_account_holder_ask": "Send the account holder name:",
    "adm_account_added": "Number saved ✅",
    "adm_settings_title": "⚙️ <b>Limits & fees</b>",
    "adm_setting_ask": "Send the new value for <b>{label}</b>\n(current: {current})",
    "adm_setting_saved": "Saved ✅",
    "adm_setting_invalid": "That's not a valid number ❌",
    "adm_texts_title": "📝 <b>Texts</b>",
    "adm_text_ask": "Send the new text for <b>{label}</b>:",
    "adm_search_ask": "Send a reference, an account number or a Telegram username:",
    "adm_search_none": "No results ❌",
    "adm_search_user": (
        "👤 {name} {username}\n"
        "ID: <code>{tg_id}</code>\n"
        "Requests: {count}\n"
        "Banned: {banned}"
    ),
    "adm_ban_ask": "Send the customer's ID or username to ban or unban:",
    "adm_ban_done": "<code>{tg_id}</code> banned 🚫",
    "adm_unban_done": "<code>{tg_id}</code> unbanned ✅",
    "adm_broadcast_text": "Send the message text:",
    "adm_broadcast_segment": "Send it to which segment?",
    "adm_seg_all": "Everyone",
    "adm_seg_active": "Active in the last 7 days",
    "adm_seg_pending": "With open requests",
    "adm_seg_topup": "Top-up customers",
    "adm_broadcast_confirm": "This goes to <b>{count}</b> customers:\n\n{text}\n\nAre you sure?",
    "adm_broadcast_done": "Sent ✅\nDelivered: {sent}\nFailed: {failed}",
    "adm_export_title": "📤 <b>Export requests</b>",
    "adm_export_ask": "Choose the period and format:",
    "adm_export_empty": "No requests in that period.",
    "adm_canned_title": "⚡ <b>Quick replies</b>\n(tap a reply to delete it)",
    "adm_canned_add": "➕ Add reply",
    "adm_canned_ask": "Send the quick reply text:",
    "adm_canned_added": "Added ✅",
    "adm_backup_done": "Backup created ✅\n<code>{path}</code>",
    "adm_backup_failed": "Backups only run on SQLite 😅",
    # ---------- admin buttons ----------
    "adm_btn_pending": "📥 Requests under review",
    "adm_btn_stats": "📊 Statistics",
    "adm_btn_platforms": "🧩 Platforms",
    "adm_btn_accounts": "🏦 Receiving numbers",
    "adm_btn_settings": "⚙️ Limits & fees",
    "adm_btn_texts": "📝 Texts",
    "adm_btn_search": "🔍 Search",
    "adm_btn_ban": "🚫 Ban / unban",
    "adm_btn_broadcast": "📣 Broadcast",
    "adm_btn_export": "📤 Export requests",
    "adm_btn_canned": "⚡ Quick replies",
    "adm_btn_backup": "💾 Backup now",
    "adm_btn_confirm": "✅ Confirm",
    "adm_btn_reject": "❌ Reject",
    "adm_btn_msg": "✉️ Message customer",
    "adm_btn_proof": "📸 Transfer proof",
    "adm_btn_done": "✅ Transferred",
}
