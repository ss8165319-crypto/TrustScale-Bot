# ================================================================
#   TrustScale AI — Telegram Consultative Sales Bot
#   Stack  : pyTelegramBotAPI + Google Gemini 1.5 Flash + Flask
#   Mode   : Webhook (PythonAnywhere) OR Long-Polling (local dev)
#
#   SETUP: Fill in your values in the CONFIG section below OR
#          set them as environment variables (recommended).
# ================================================================

import os
import time
import logging
from datetime import datetime

import telebot
import google.generativeai as genai
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from flask import Flask, request, abort

# ────────────────────────────────────────────────────────────────
#  LOGGING
# ────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)


# ────────────────────────────────────────────────────────────────
#  ★  CONFIG  — Fill these in or set as env variables  ★
# ────────────────────────────────────────────────────────────────
BOT_TOKEN       = os.environ.get("BOT_TOKEN",       "YOUR_BOT_TOKEN_HERE")
GEMINI_API_KEY  = os.environ.get("GEMINI_API_KEY",  "YOUR_GEMINI_API_KEY_HERE")
ADMIN_CHAT_ID   = os.environ.get("ADMIN_CHAT_ID",   "")   # Your personal Telegram user ID
WEBHOOK_URL     = os.environ.get("WEBHOOK_URL",     "")   # e.g. https://USERNAME.pythonanywhere.com
SUPPORT_WA      = os.environ.get("SUPPORT_WA",      "919999999999")  # Your WhatsApp number with country code

# Auto-detect mode: if WEBHOOK_URL is set → webhook, else → polling
USE_WEBHOOK = bool(WEBHOOK_URL.strip())


# ────────────────────────────────────────────────────────────────
#  INITIALISE APIs
# ────────────────────────────────────────────────────────────────
genai.configure(api_key=GEMINI_API_KEY)
gemini_model = genai.GenerativeModel("gemini-1.5-flash")

bot       = telebot.TeleBot(BOT_TOKEN, parse_mode="Markdown")
flask_app = Flask(__name__)


# ================================================================
#  SERVICE CATALOGUE
# ================================================================
SERVICES: dict = {
    "ai_bot": {
        "name"    : "🤖 AI Support Bot",
        "setup"   : 15_000,
        "monthly" : 5_000,
        "questions": [
            {
                "text"   : "📞 Kya aapke business mein customer calls ya messages *miss* ho jaate hain?",
                "options": [
                    "😰 Haan, bahut zyada miss hote hain!",
                    "😐 Kabhi kabhi hota hai",
                    "😊 Nahi, hum sab handle kar lete hain",
                ],
            },
            {
                "text"   : "⏰ Aapki support team din mein *kitne ghante* available rehti hai?",
                "options": [
                    "🌑 Sirf office hours (9 AM – 6 PM)",
                    "⚡ Part-time / Inconsistent schedule",
                    "🌍 24 × 7 fully available hai",
                ],
            },
            {
                "text"   : "🔁 Customers baar baar *wahi same FAQs* poochte hain kya?",
                "options": [
                    "🔥 Haan! Yeh toh daily hota hai",
                    "🤔 Thoda bahut",
                    "✅ Mostly unique queries hoti hain",
                ],
            },
        ],
    },
    "maps": {
        "name"    : "📍 Google Maps Management",
        "setup"   : 5_000,
        "monthly" : 3_000,
        "questions": [
            {
                "text"   : "🗺️ Kya aapka *Google Business Profile* properly optimize hai?",
                "options": [
                    "❌ Nahi — bilkul basic hai ya hai hi nahi",
                    "🤷 Honestly pata nahi",
                    "✅ Haan, well-managed hai",
                ],
            },
            {
                "text"   : "⭐ Aap customer Google Reviews ka *kitna reply* dete hain?",
                "options": [
                    "😶 Mostly reply nahi karte",
                    "🙂 Kabhi kabhi karte hain",
                    "💯 Regularly aur jaldi reply karte hain",
                ],
            },
            {
                "text"   : "📊 '*Near me*' searches se monthly *kitne new customers* aate hain?",
                "options": [
                    "😞 Almost zero — bahut hi kaam",
                    "📈 Thode aate hain — improve ho sakta hai",
                    "🚀 Accha footfall already hai",
                ],
            },
        ],
    },
    "leads": {
        "name"    : "🎯 Lead Generation",
        "setup"   : 10_000,
        "monthly" : 5_000,
        "questions": [
            {
                "text"   : "🤔 Aap leads *mainly kahan se* generate kar rahe hain abhi?",
                "options": [
                    "🤝 Sirf word-of-mouth / referrals pe dependent",
                    "📱 Social media + kuch ads chal rahe hain",
                    "⚡ Multiple active channels use kar rahe hain",
                ],
            },
            {
                "text"   : "💸 Har mahine ads pe *approximately kitna kharcha* ho raha hai?",
                "options": [
                    "💰 ₹0 – ₹5,000",
                    "💰💰 ₹5,000 – ₹20,000",
                    "💰💰💰 ₹20,000 se bhi zyada",
                ],
            },
            {
                "text"   : "📈 Incoming leads mein se *kitne % convert* hote hain actual customers mein?",
                "options": [
                    "😢 5% se bhi kaam — bahut disappointing hai",
                    "😐 5–15% — average hai",
                    "😄 15%+ — accha hai!",
                ],
            },
        ],
    },
    "combo": {
        "name"    : "🚀 All-in-One Growth Suite",
        "setup"   : 22_000,
        "monthly" : 10_000,
        "questions": [
            {
                "text"   : "🎯 Abhi aapka *sabse bada business pain point* kya hai?",
                "options": [
                    "😟 Leads hi nahi aa rahe",
                    "😤 Customers engage / retain nahi hote",
                    "😓 Online presence bahut weak hai",
                ],
            },
            {
                "text"   : "⏳ Aap business ko *kitne time mein* seriously scale karna chahte hain?",
                "options": [
                    "🔥 Urgent — next 1–3 months mein results chahiye!",
                    "📅 6 months ka realistic plan banana hai",
                    "🗓️ 1 saal ka long-term vision hai",
                ],
            },
            {
                "text"   : "💼 Kya pehle kabhi kisi *digital marketing agency* se kaam kiya hai?",
                "options": [
                    "🆕 Nahi — pehli baar explore kar raha/rahi hoon",
                    "😞 Haan, lekin expected results nahi mile",
                    "✅ Haan, aur kafi acche results bhi mile!",
                ],
            },
        ],
    },
}


# ================================================================
#  USER STATE MANAGEMENT (in-memory; survives single process)
# ================================================================
user_states: dict[int, dict] = {}


def get_state(uid: int) -> dict:
    if uid not in user_states:
        user_states[uid] = _fresh_state()
    return user_states[uid]


def reset_state(uid: int) -> dict:
    user_states[uid] = _fresh_state()
    return user_states[uid]


def _fresh_state() -> dict:
    return {
        "stage"        : "welcome",   # welcome|diagnostic|report|pitch|booking|contact|done
        "service"      : None,        # service key string
        "q_index"      : 0,           # current question pointer
        "answers"      : [],          # list[int] — chosen option indices
        "booking_type" : None,        # "urgent" | "later"
        "user_name"    : "",
    }


# ================================================================
#  KEYBOARDS
# ================================================================
def kb_services() -> InlineKeyboardMarkup:
    mk = InlineKeyboardMarkup(row_width=1)
    mk.add(
        InlineKeyboardButton("🤖  AI Support Bot",                       callback_data="svc_ai_bot"),
        InlineKeyboardButton("📍  Google Maps Management",               callback_data="svc_maps"),
        InlineKeyboardButton("🎯  Lead Generation",                      callback_data="svc_leads"),
        InlineKeyboardButton("🚀  All-in-One Growth Suite  ⭐ Best Value", callback_data="svc_combo"),
    )
    return mk


def kb_options(options: list) -> InlineKeyboardMarkup:
    mk = InlineKeyboardMarkup(row_width=1)
    for i, opt in enumerate(options):
        mk.add(InlineKeyboardButton(opt, callback_data=f"ans_{i}"))
    return mk


def kb_booking() -> InlineKeyboardMarkup:
    mk = InlineKeyboardMarkup(row_width=1)
    mk.add(
        InlineKeyboardButton("🚨  Urgent Call — Next 60 Minutes", callback_data="book_urgent"),
        InlineKeyboardButton("📅  Schedule for Later",             callback_data="book_later"),
    )
    return mk


def kb_restart() -> InlineKeyboardMarkup:
    mk = InlineKeyboardMarkup()
    mk.add(InlineKeyboardButton("🔄  Doosri Service Dekhein", callback_data="restart"))
    return mk


# ================================================================
#  GEMINI — PERSONALISED ROI REPORT
# ================================================================
def generate_roi_report(service_key: str, answers: list) -> str:
    svc = SERVICES[service_key]
    qa_text = "\n".join(
        f"Q{i+1}: {q['text'].replace('*', '')}\nA: {q['options'][a]}"
        for i, (q, a) in enumerate(zip(svc["questions"], answers))
    )

    prompt = f"""
You are a senior business consultant for TrustScale AI, a premium AI & digital marketing agency in India.
Based on the client responses below, write a SHORT, PUNCHY, PERSONALISED ROI & Savings Report.

Language: Hinglish (conversational Hindi + English mix). Warm, empathetic, NOT salesy.
Formatting: Telegram Markdown (*bold*, bullet points with •).

Service the client is considering: {svc["name"]}

Client's Diagnostic Answers:
{qa_text}

Write the report in EXACTLY this structure:

📊 *Aapki Current Situation:*
(2 tight lines — reflect their actual answers honestly, be specific, show you understood their pain)

💸 *Estimated Monthly Loss (Without This Service):*
(ONE realistic ₹ figure range, e.g. ₹18,000 – ₹35,000 — justify briefly in 1 line)

✅ *{svc["name"]} se aapko kya milega:*
• (Specific hours saved per month)
• (Specific extra revenue OR cost saved in ₹)
• (One key business outcome — leads, reviews, response rate, etc.)

🎯 *Expected ROI in 3 Months:*
(One punchy line with a %, e.g. "Har ₹1 investment pe ₹4 wapas — yani 400% ROI 🎯")

Hard rules:
— Total under 180 words
— DO NOT mention pricing AT ALL
— Numbers must feel realistic and grounded, not exaggerated
— End on an encouraging, forward-looking note
"""
    try:
        resp = gemini_model.generate_content(prompt)
        return resp.text.strip()
    except Exception as exc:
        log.error("Gemini API error: %s", exc)
        # Graceful fallback — never leave user without a report
        return (
            "📊 *Aapki Current Situation:*\n"
            "Aapke answers se clearly pata chalta hai ki abhi kafi valuable "
            "opportunities aur revenue miss ho raha hai.\n\n"
            "💸 *Estimated Monthly Loss:* ₹15,000 – ₹40,000+\n\n"
            f"✅ *{svc['name']} se aapko kya milega:*\n"
            "• Har mahine 30–50 hours ki manual work bachegi\n"
            "• 25–35% zyada revenue generate hoga\n"
            "• Customer satisfaction aur retention dramatically improve hogi\n\n"
            "🎯 *Expected ROI in 3 Months:* Har ₹1 pe ₹3–₹4 wapas — yani 300–400% ROI! 🎯"
        )


# ================================================================
#  SAFE SEND / EDIT HELPERS
# ================================================================
def _send(chat_id: int, text: str, **kwargs):
    try:
        return bot.send_message(chat_id, text, **kwargs)
    except Exception as exc:
        log.error("send_message failed (chat=%s): %s", chat_id, exc)


def _edit_text(chat_id: int, msg_id: int, text: str, **kwargs):
    try:
        return bot.edit_message_text(text, chat_id=chat_id, message_id=msg_id, **kwargs)
    except Exception as exc:
        log.warning("edit_message_text: %s", exc)


def _edit_markup(chat_id: int, msg_id: int, markup=None):
    try:
        bot.edit_message_reply_markup(chat_id=chat_id, message_id=msg_id, reply_markup=markup)
    except Exception as exc:
        log.warning("edit_reply_markup: %s", exc)


# ================================================================
#  CORE FLOW HELPERS
# ================================================================
def ask_next_question(chat_id: int, uid: int):
    """Send the next MCQ or trigger report generation if all done."""
    state = get_state(uid)
    svc   = SERVICES[state["service"]]
    qi    = state["q_index"]
    total = len(svc["questions"])

    if qi >= total:
        _trigger_report(chat_id, uid)
        return

    q = svc["questions"][qi]
    _send(
        chat_id,
        f"*Sawaal {qi + 1} / {total}:*\n\n{q['text']}",
        reply_markup=kb_options(q["options"]),
    )


def _trigger_report(chat_id: int, uid: int):
    """Generate AI report → show it → then reveal pricing (The Pitch)."""
    state = get_state(uid)
    state["stage"] = "report"

    bot.send_chat_action(chat_id, "typing")
    _send(
        chat_id,
        "🔍 *Aapke answers ka analysis ho raha hai...*\n"
        "Ek second — aapke liye personalised report teyaar ho rahi hai! ✨",
    )

    time.sleep(1)
    report_md = generate_roi_report(state["service"], state["answers"])
    svc = SERVICES[state["service"]]

    # ── The Reveal ────────────────────────────────────────────
    _send(
        chat_id,
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "📋 *AAPKI PERSONALISED ROI REPORT*\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        + report_md,
    )

    time.sleep(1.5)

    # ── The Pitch ─────────────────────────────────────────────
    state["stage"] = "pitch"
    _send(
        chat_id,
        f"💎 *{svc['name']} — Investment Details*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🔧 *One-time Setup Fee :* ₹{svc['setup']:,}\n"
        f"📅 *Monthly Retainer   :* ₹{svc['monthly']:,} / month\n\n"
        f"📦 *Isme Shamil Hai:*\n"
        f"• Complete setup & dedicated onboarding session\n"
        f"• Assigned Account Manager (direct WhatsApp access)\n"
        f"• Weekly performance dashboard reports\n"
        f"• Priority support — WhatsApp + Email\n\n"
        f"💡 *Quick Math:* Agar yeh service sirf *1 extra customer per month* laaye,\n"
        f"toh yeh apna poora monthly cost pehle hi mahine mein recover kar leti hai! 🎯\n\n"
        f"_Toh aap kya prefer karenge?_ 👇",
        reply_markup=kb_booking(),
    )


def _ask_whatsapp(chat_id: int):
    _send(
        chat_id,
        "📱 *Ek Last Step!*\n\n"
        "Aapka *WhatsApp number* enter karein — "
        "taaki hum aapki booking confirm kar sakein:\n\n"
        "_(Sirf 10 digits, e.g._ `9876543210`_)_",
    )


def _confirm_and_notify(chat_id: int, uid: int, phone: str, user):
    """Send confirmation to user + lead alert to admin."""
    state = get_state(uid)
    svc   = SERVICES[state["service"]]
    state["stage"] = "done"

    btype         = state["booking_type"]
    booking_label = "🚨 Urgent Call (next 60 mins)" if btype == "urgent" else "📅 Scheduled Call"
    next_step     = (
        "• Agle *60 minutes* mein aapko callback aayegi! 🔥"
        if btype == "urgent"
        else "• Humara team aaj ya kal *aapki convenience* ke hisaab se call karega! 📅"
    )

    # ── User confirmation ──────────────────────────────────────
    _send(
        chat_id,
        f"🎉 *Shukriya {user.first_name} ji! Booking Confirmed!* ✅\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📋 *Booking Summary:*\n"
        f"• 🛠️  Service   : {svc['name']}\n"
        f"• 📞  Booking  : {booking_label}\n"
        f"• 📱  WhatsApp : +{phone}\n\n"
        f"⏭️  *Aage kya hoga:*\n{next_step}\n\n"
        f"Koi bhi urgent sawaal ho toh hamen seedha WhatsApp karein:\n"
        f"👉 [TrustScale AI Support](https://wa.me/{SUPPORT_WA})\n\n"
        f"_TrustScale AI ki taraf se bahut bahut dhanyawaad! 🙏_\n"
        f"_Aapke business ka ek naaya aur exciting chapter shuru hone wala hai!_ 🚀",
        reply_markup=kb_restart(),
        disable_web_page_preview=True,
    )

    # ── Admin notification ─────────────────────────────────────
    if ADMIN_CHAT_ID:
        answers_summary = "\n".join(
            f"  Q{i+1}: {q['text'].replace('*','')[:50]}…\n"
            f"      ➜ {q['options'][a]}"
            for i, (q, a) in enumerate(zip(svc["questions"], state["answers"]))
        )
        urgency_flag = (
            "⚡ *URGENT — CALL WITHIN 60 MINS!* ⚡"
            if btype == "urgent"
            else "📅 Schedule at lead's convenience"
        )
        admin_msg = (
            f"🔔 *NEW LEAD — TrustScale AI Bot*\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"👤 *Lead Info:*\n"
            f"• Name       : {user.first_name} {user.last_name or ''}\n"
            f"• Username   : @{user.username or 'N/A'}\n"
            f"• Telegram ID: `{uid}`\n"
            f"• WhatsApp   : `+{phone}`\n"
            f"• Timestamp  : {datetime.now().strftime('%d %b %Y, %I:%M %p')}\n\n"
            f"🛠️  *Service Interest:*\n"
            f"• {svc['name']}\n"
            f"• Setup ₹{svc['setup']:,}  |  Monthly ₹{svc['monthly']:,}\n\n"
            f"📊 *Booking Type:* {urgency_flag}\n\n"
            f"📝 *Diagnostic Answers:*\n{answers_summary}\n\n"
            f"{'⚡ TAKE ACTION NOW — DO NOT DELAY! ⚡' if btype == 'urgent' else '📌 Follow up within 24 hours.'}"
        )
        try:
            bot.send_message(ADMIN_CHAT_ID, admin_msg)
        except Exception as exc:
            log.error("Admin notification failed: %s", exc)


# ================================================================
#  TELEGRAM HANDLERS
# ================================================================

# ── /start ────────────────────────────────────────────────────
@bot.message_handler(commands=["start", "menu", "help"])
def cmd_start(msg):
    uid = msg.from_user.id
    state = reset_state(uid)
    state["stage"]     = "welcome"
    state["user_name"] = msg.from_user.first_name or "Dost"

    _send(
        msg.chat.id,
        f"👋 *Namaste {state['user_name']} ji!*\n\n"
        f"Aapka *TrustScale AI* mein swagat hai! 🚀\n\n"
        f"Hum chhote aur medium businesses ko *AI + Digital Marketing* "
        f"ke through next level pe le jaate hain — guaranteed results ke saath.\n\n"
        f"👇 *Kaunsi service mein aapki interest hai?*",
        reply_markup=kb_services(),
    )


# ── Service selection ─────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data.startswith("svc_"))
def cb_service(call):
    uid     = call.from_user.id
    svc_key = call.data[4:]   # strip "svc_"

    if svc_key not in SERVICES:
        bot.answer_callback_query(call.id, "⚠️ Invalid option!")
        return

    state = get_state(uid)
    state.update({
        "service" : svc_key,
        "q_index" : 0,
        "answers" : [],
        "stage"   : "diagnostic",
    })

    svc = SERVICES[svc_key]
    _edit_text(
        call.message.chat.id,
        call.message.message_id,
        f"✅ Aapne choose kiya: *{svc['name']}*\n\n"
        f"Zabardast choice! 🙌\n\n"
        f"Ab main aapki situation better samajhne ke liye kuch "
        f"*quick questions* poochhta hoon.\n"
        f"_Sirf 2–3 minutes lagenge!_ 😊",
    )

    ask_next_question(call.message.chat.id, uid)
    bot.answer_callback_query(call.id)


# ── MCQ answers ───────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data.startswith("ans_"))
def cb_answer(call):
    uid   = call.from_user.id
    state = get_state(uid)

    if state["stage"] != "diagnostic":
        bot.answer_callback_query(call.id, "Pehle /start karein!")
        return

    ans_idx = int(call.data[4:])   # strip "ans_"
    svc     = SERVICES[state["service"]]
    qi      = state["q_index"]

    if ans_idx >= len(svc["questions"][qi]["options"]):
        bot.answer_callback_query(call.id, "Invalid option!")
        return

    chosen_text = svc["questions"][qi]["options"][ans_idx]
    state["answers"].append(ans_idx)
    state["q_index"] += 1

    # Grey-out the question by replacing it with the selected answer
    _edit_text(
        call.message.chat.id,
        call.message.message_id,
        f"✅ *{chosen_text}*",
    )

    bot.answer_callback_query(call.id, "Got it! ✅")
    ask_next_question(call.message.chat.id, uid)


# ── Booking choice ────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data.startswith("book_"))
def cb_booking(call):
    uid   = call.from_user.id
    state = get_state(uid)

    btype = "urgent" if call.data == "book_urgent" else "later"
    state["booking_type"] = btype
    state["stage"]        = "contact"

    ack = (
        "🚨 *Urgent Call — Bilkul sahi decision!*\n"
        "Agle 60 minutes mein aapko callback aayegi! 🔥"
        if btype == "urgent"
        else
        "📅 *Scheduled Call — Perfect choice!*\n"
        "Hum aapko convenient time pe call karenge! 😊"
    )

    _edit_text(call.message.chat.id, call.message.message_id, ack)
    _ask_whatsapp(call.message.chat.id)
    bot.answer_callback_query(call.id)


# ── Restart flow ──────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "restart")
def cb_restart(call):
    uid = call.from_user.id
    reset_state(uid)
    get_state(uid)["stage"] = "welcome"

    _send(
        call.message.chat.id,
        "🔄 *Chaliye doosri service explore karte hain!*\n\n"
        "Kaun si service mein interest hai? 👇",
        reply_markup=kb_services(),
    )
    bot.answer_callback_query(call.id)


# ── All text messages ─────────────────────────────────────────
@bot.message_handler(func=lambda m: True, content_types=["text"])
def handle_text(msg):
    uid   = msg.from_user.id
    state = get_state(uid)
    stage = state["stage"]

    # ── WhatsApp number collection ──────────────────────────
    if stage == "contact":
        raw   = msg.text.strip()
        phone = (
            raw.replace(" ", "")
               .replace("-", "")
               .replace("+91", "")
               .replace("+", "")
               .lstrip("0")
        )

        if not phone.isdigit() or len(phone) < 10:
            _send(
                msg.chat.id,
                "⚠️ *Valid 10-digit WhatsApp number enter karein please!*\n"
                "_(e.g._ `9876543210` _ya_ `+91 98765 43210`_)_",
            )
            return

        _confirm_and_notify(msg.chat.id, uid, phone, msg.from_user)
        return

    # ── Everything else ────────────────────────────────────
    if stage in ("welcome", "done", "welcome"):
        _send(
            msg.chat.id,
            "👋 */start* karein aur humari services dekhein! 😊",
            reply_markup=kb_services(),
        )
    else:
        _send(
            msg.chat.id,
            "Kripya *buttons* use karein ya /start se fresh start karein! 🙏",
        )


# ================================================================
#  FLASK — WEBHOOK ENDPOINT (used on PythonAnywhere)
# ================================================================
@flask_app.route(f"/{BOT_TOKEN}", methods=["POST"])
def webhook():
    if request.headers.get("content-type") != "application/json":
        abort(403)
    update = telebot.types.Update.de_json(request.get_data().decode("utf-8"))
    bot.process_new_updates([update])
    return "OK", 200


@flask_app.route("/")
def index():
    return "🚀 TrustScale AI Bot is Running!", 200


# ================================================================
#  ENTRY POINT
# ================================================================
if __name__ == "__main__":
    if USE_WEBHOOK:
        # ── Webhook mode (PythonAnywhere / any web host) ──────
        bot.remove_webhook()
        time.sleep(0.5)
        webhook_endpoint = f"{WEBHOOK_URL.rstrip('/')}/{BOT_TOKEN}"
        bot.set_webhook(url=webhook_endpoint)
        log.info("✅ Webhook set → %s", webhook_endpoint)
        flask_app.run(host="0.0.0.0", port=5000, debug=False)
    else:
        # ── Long-polling mode (local development) ────────────
        log.info("🚀 TrustScale AI Bot LIVE — Long-Polling Mode")
        bot.remove_webhook()
        bot.infinity_polling(timeout=10, long_polling_timeout=5)
