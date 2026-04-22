import re, time, asyncio
from pyrogram import Client, filters
from pyrogram.types import Message
from pyrogram.enums import ChatMemberStatus, ParseMode

from bot import Bot
from database.database import dbclient
from config import DB_NAME

mr_db = dbclient[DB_NAME]
mr_col = mr_db["massreport_settings"]

REPORT_KEYWORDS = re.compile(
    r"\b(mass\s*report|report\s*(this|him|her|dia|akun|user|admin|bot)|"
    r"laporkan|laporin|lapor\s*akun|spam\s*report|raid\s*report|"
    r"report\s*semua|yuk\s*report|ayo\s*report|bantu\s*report|"
    r"tolong\s*report)\b",
    re.IGNORECASE
)

# Track: {chat_id: [(user_id, timestamp), ...]}
_report_tracker = {}
WINDOW = 60  # seconds
THRESHOLD = 3  # messages in window

async def is_group_admin(client, chat_id, user_id):
    try:
        member = await client.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except:
        return False

def is_mr_on(chat_id):
    data = mr_col.find_one({"_id": chat_id})
    return data and data.get("enabled", False)

def set_mr(chat_id, enabled):
    mr_col.update_one({"_id": chat_id}, {"$set": {"enabled": enabled}}, upsert=True)

def is_report_message(text):
    if not text:
        return False
    return bool(REPORT_KEYWORDS.search(text))

def track_report(chat_id, user_id):
    now = time.time()
    if chat_id not in _report_tracker:
        _report_tracker[chat_id] = []
    _report_tracker[chat_id] = [
        (uid, ts) for uid, ts in _report_tracker[chat_id] if now - ts < WINDOW
    ]
    _report_tracker[chat_id].append((user_id, now))
    return len(_report_tracker[chat_id]) >= THRESHOLD


@Bot.on_message(filters.command("massreport") & filters.group)
async def toggle_massreport(client: Client, message: Message):
    chat_id = message.chat.id
    if not await is_group_admin(client, chat_id, message.from_user.id):
        await message.reply("\u26a0\ufe0f Command ini hanya untuk admin!")
        return
    if len(message.command) < 2:
        status = "\u2705 Aktif" if is_mr_on(chat_id) else "\u274c Nonaktif"
        await message.reply(
            f"\ud83d\udea8 <b>Mass Report Protection:</b> {status}\n\n"
            f"<code>/massreport on</code> atau <code>/massreport off</code>",
            parse_mode=ParseMode.HTML
        )
        return
    action = message.command[1].lower()
    if action == "on":
        set_mr(chat_id, True)
        await message.reply(
            "\ud83d\udea8 <b>Mass Report Protection diaktifkan!</b>\n\n"
            "Pesan yang mengajak mass report akan otomatis dihapus.",
            parse_mode=ParseMode.HTML
        )
    elif action == "off":
        set_mr(chat_id, False)
        await message.reply("\ud83d\udea8 <b>Mass Report Protection dinonaktifkan!</b>", parse_mode=ParseMode.HTML)
    else:
        await message.reply("\u26a0\ufe0f <code>/massreport on/off</code>", parse_mode=ParseMode.HTML)


@Bot.on_message(filters.group & filters.text & ~filters.service, group=6)
async def massreport_handler(client: Client, message: Message):
    if not message.chat or not message.from_user:
        return
    chat_id = message.chat.id
    user_id = message.from_user.id
    if not is_mr_on(chat_id):
        return
    if message.from_user.is_bot:
        return
    if await is_group_admin(client, chat_id, user_id):
        return

    text = message.text or ""
    if not is_report_message(text):
        return

    try:
        await message.delete()
    except:
        pass

    is_mass = track_report(chat_id, user_id)
    if is_mass:
        count = len(_report_tracker.get(chat_id, []))
        await client.send_message(chat_id,
            f"\ud83d\udea8 <b>PERINGATAN: Mass Report Terdeteksi!</b>\n\n"
            f"Terdeteksi {count} pesan ajakan report dalam 60 detik terakhir.\n"
            f"Admin harap waspada terhadap serangan koordinasi report.",
            parse_mode=ParseMode.HTML
        )
        _report_tracker[chat_id] = []
    else:
        await client.send_message(chat_id,
            f"\u26a0\ufe0f Pesan ajakan report dari {message.from_user.mention} dihapus otomatis.",
            parse_mode=ParseMode.HTML
        )
