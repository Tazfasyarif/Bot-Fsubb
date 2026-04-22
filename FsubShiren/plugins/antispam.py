import re
from pyrogram import Client, filters
from pyrogram.types import Message
from pyrogram.enums import ChatMemberStatus, ParseMode

from bot import Bot
from database.database import dbclient
from config import DB_NAME

antispam_db = dbclient[DB_NAME]
antispam_col = antispam_db["antispam"]

URL_REGEX = re.compile(
    r'(?:https?://|www\.|t\.me/|tg://|bit\.ly/|goo\.gl/|'
    r'[a-zA-Z0-9][-a-zA-Z0-9]*\.[a-zA-Z]{2,}(?:/\S*)?)',
    re.IGNORECASE
)

async def is_group_admin(client, chat_id, user_id):
    try:
        member = await client.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except:
        return False

def is_antispam_on(chat_id):
    data = antispam_col.find_one({"_id": chat_id})
    return data and data.get("enabled", False)

def set_antispam(chat_id, enabled):
    antispam_col.update_one({"_id": chat_id}, {"$set": {"enabled": enabled}}, upsert=True)

def contains_url(text):
    if not text:
        return False
    return bool(URL_REGEX.search(text))

@Bot.on_message(filters.command("antispam") & filters.group)
async def toggle_antispam(client: Client, message: Message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    if not await is_group_admin(client, chat_id, user_id):
        await message.reply("⚠️ ʜᴀɴʏᴀ ᴀᴅᴍɪɴ ɢʀᴏᴜᴘ ʏᴀɴɢ ʙɪꜱᴀ ᴍᴇɴɢɢᴜɴᴀᴋᴀɴ ᴄᴏᴍᴍᴀɴᴅ ɪɴɪ!")
        return
    if len(message.command) < 2:
        status = "✅ ᴀᴋᴛɪꜰ" if is_antispam_on(chat_id) else "❌ ɴᴏɴᴀᴋᴛɪꜰ"
        await message.reply(f"🚫 <b>ᴀɴᴛɪ ꜱᴘᴀᴍ ꜱᴛᴀᴛᴜꜱ:</b> {status}\n\nɢᴜɴᴀᴋᴀɴ <code>/antispam on</code> ᴀᴛᴀᴜ <code>/antispam off</code>", parse_mode=ParseMode.HTML)
        return
    action = message.command[1].lower()
    if action == "on":
        set_antispam(chat_id, True)
        await message.reply("🚫 <b>ᴀɴᴛɪ ꜱᴘᴀᴍ ʙᴇʀʜᴀꜱɪʟ ᴅɪᴀᴋᴛɪꜰᴋᴀɴ!</b>\n\nꜱᴇᴍᴜᴀ ᴘᴇꜱᴀɴ ʏᴀɴɢ ᴍᴇɴɢᴀɴᴅᴜɴɢ ᴜʀʟ ᴀᴋᴀɴ ᴏᴛᴏᴍᴀᴛɪꜱ ᴅɪʜᴀᴘᴜꜱ.\nᴀᴅᴍɪɴ ᴅɪᴋᴇᴄᴜᴀʟɪᴋᴀɴ.", parse_mode=ParseMode.HTML)
    elif action == "off":
        set_antispam(chat_id, False)
        await message.reply("🚫 <b>ᴀɴᴛɪ ꜱᴘᴀᴍ ʙᴇʀʜᴀꜱɪʟ ᴅɪɴᴏɴᴀᴋᴛɪꜰᴋᴀɴ!</b>", parse_mode=ParseMode.HTML)
    else:
        await message.reply("⚠️ ɢᴜɴᴀᴋᴀɴ <code>/antispam on</code> ᴀᴛᴀᴜ <code>/antispam off</code>", parse_mode=ParseMode.HTML)

@Bot.on_message(filters.group & ~filters.service, group=2)
async def antispam_handler(client: Client, message: Message):
    if not message.chat:
        return
    chat_id = message.chat.id
    if not is_antispam_on(chat_id):
        return
    if message.from_user:
        if await is_group_admin(client, chat_id, message.from_user.id):
            return
    text_to_check = message.text or message.caption or ""
    if contains_url(text_to_check):
        try:
            await message.delete()
        except:
            pass
    # Also check entities for hidden URLs
    entities = message.entities or message.caption_entities or []
    for entity in entities:
        if entity.type.name in ("URL", "TEXT_LINK"):
            try:
                await message.delete()
            except:
                pass
            break
