import re, time, asyncio
from pyrogram import Client, filters
from pyrogram.types import Message
from pyrogram.enums import ChatMemberStatus, ParseMode, ChatType

from bot import Bot
from database.database import dbclient
from config import DB_NAME

biocheck_db = dbclient[DB_NAME]
biocheck_col = biocheck_db["biocheck"]

URL_REGEX = re.compile(
    r'(?:https?://|www\\.|t\\.me/|tg://|bit\\.ly/|goo\\.gl/|'
    r'[a-zA-Z0-9][-a-zA-Z0-9]*\\.[a-zA-Z]{2,}(?:/\\S*)?)',
    re.IGNORECASE
)

# Cache: {(chat_id, user_id): last_check_time}
_bio_cache = {}
CACHE_TTL = 600  # 10 minutes

async def is_group_admin(client, chat_id, user_id):
    try:
        member = await client.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except:
        return False

def is_biocheck_on(chat_id):
    data = biocheck_col.find_one({"_id": chat_id})
    return data and data.get("enabled", False)

def set_biocheck(chat_id, enabled):
    biocheck_col.update_one({"_id": chat_id}, {"$set": {"enabled": enabled}}, upsert=True)

def has_url(text):
    if not text:
        return False
    return bool(URL_REGEX.search(text))


@Bot.on_message(filters.command("biocheck") & filters.group)
async def toggle_biocheck(client: Client, message: Message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    if not await is_group_admin(client, chat_id, user_id):
        await message.reply("\u26a0\ufe0f \u1d04\u1d0f\u1d0d\u1d0d\u1d00\u0274\u1d05 \u026a\u0274\u026a \u029c\u1d00\u0274\u028f\u1d00 \u1d1c\u0274\u1d1b\u1d1c\u1d0b \u1d00\u1d05\u1d0d\u026a\u0274!")
        return
    if len(message.command) < 2:
        status = "\u2705 \u1d00\u1d0b\u1d1b\u026a\ua730" if is_biocheck_on(chat_id) else "\u274c \u0274\u1d0f\u0274\u1d00\u1d0b\u1d1b\u026a\ua730"
        await message.reply(f"\ud83d\udd12 <b>Bio Check:</b> {status}\n\n<code>/biocheck on</code> \u1d00\u1d1b\u1d00\u1d1c <code>/biocheck off</code>", parse_mode=ParseMode.HTML)
        return
    action = message.command[1].lower()
    if action == "on":
        set_biocheck(chat_id, True)
        await message.reply("\ud83d\udd12 <b>Bio Check \u1d05\u026a\u1d00\u1d0b\u1d1b\u026a\ua730\u1d0b\u1d00\u0274!</b>\n\nPesan dari user yang memiliki link di bio akan otomatis dihapus.", parse_mode=ParseMode.HTML)
    elif action == "off":
        set_biocheck(chat_id, False)
        await message.reply("\ud83d\udd12 <b>Bio Check \u1d05\u026a\u0274\u1d0f\u0274\u1d00\u1d0b\u1d1b\u026a\ua730\u1d0b\u1d00\u0274!</b>", parse_mode=ParseMode.HTML)
    else:
        await message.reply("\u26a0\ufe0f <code>/biocheck on</code> atau <code>/biocheck off</code>", parse_mode=ParseMode.HTML)


@Bot.on_message(filters.group & ~filters.service, group=3)
async def biocheck_handler(client: Client, message: Message):
    if not message.chat or not message.from_user:
        return
    chat_id = message.chat.id
    user_id = message.from_user.id
    if not is_biocheck_on(chat_id):
        return
    if message.from_user.is_bot:
        return
    if await is_group_admin(client, chat_id, user_id):
        return

    cache_key = (chat_id, user_id)
    now = time.time()
    cached = _bio_cache.get(cache_key)
    if cached is not None:
        has_link, check_time = cached
        if (now - check_time) < CACHE_TTL:
            if has_link:
                try:
                    await message.delete()
                except:
                    pass
            return

    try:
        user = await client.get_users(user_id)
        bio = ""
        if user:
            full = await client.get_chat(user_id)
            bio = full.bio or ""
    except:
        _bio_cache[cache_key] = (False, now)
        return

    if has_url(bio):
        _bio_cache[cache_key] = (True, now)
        try:
            await message.delete()
        except:
            pass
    else:
        _bio_cache[cache_key] = (False, now)
