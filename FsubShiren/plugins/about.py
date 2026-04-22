import os, asyncio
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.errors import FloodWait
from bot import Bot
from config import (CUSTOM_CAPTION, DISABLE_CHANNEL_BUTTON, PROTECT_CONTENT,
    START_PIC, ABOUT_TXT, HELP_TXT, FORCE_PIC_LINK, FORCE_MSG_LINK, FSUB_LINK_CHANNELS)
from helper_func import is_subscribed_link, decode, get_messages
from database.database import add_user, present_user

def build_channel_buttons(invitelinks, channels):
    buttons = []; row = []
    for idx, channel_id in enumerate(channels):
        if channel_id in invitelinks:
            row.append(InlineKeyboardButton(text=f"📢 ᴄʜᴀɴɴᴇʟ {idx+1}", url=invitelinks[channel_id]))
            if len(row) == 2: buttons.append(row); row = []
    if row: buttons.append(row)
    return buttons

async def process_link(client, message, base64_string):
    user_id = message.from_user.id
    if not await is_subscribed_link(client, user_id):
        buttons = build_channel_buttons(client.link_invitelinks, FSUB_LINK_CHANNELS)
        await message.reply_photo(photo=FORCE_PIC_LINK, caption=FORCE_MSG_LINK.format(
            first=message.from_user.first_name, last=message.from_user.last_name,
            username=None if not message.from_user.username else '@' + message.from_user.username,
            mention=message.from_user.mention, id=message.from_user.id
        ), reply_markup=InlineKeyboardMarkup(buttons))
        return
    string = await decode(base64_string)
    argument = string.split("-")
    if len(argument) == 3:
        try:
            start = int(int(argument[1]) / abs(client.db_channel.id))
            end = int(int(argument[2]) / abs(client.db_channel.id))
        except: return
        ids = range(start, end+1) if start <= end else list(range(start, end-1, -1))
    elif len(argument) == 2:
        try: ids = [int(int(argument[1]) / abs(client.db_channel.id))]
        except: return
    else: return
    temp_msg = await message.reply("⏳ ʟᴏᴀᴅɪɴɢ...")
    try: messages = await get_messages(client, ids)
    except: await message.reply_text("❌ ᴏᴏᴘꜱ, ᴀᴅᴀ ʏᴀɴɢ ᴇʀʀᴏʀ!"); return
    await temp_msg.delete()
    for msg in messages:
        if bool(CUSTOM_CAPTION) & bool(msg.document):
            caption = CUSTOM_CAPTION.format(previouscaption="" if not msg.caption else msg.caption.html, filename=msg.document.file_name)
        else: caption = "" if not msg.caption else msg.caption.html
        reply_markup = msg.reply_markup if DISABLE_CHANNEL_BUTTON else None
        try:
            await msg.copy(chat_id=message.from_user.id, caption=caption, parse_mode=ParseMode.HTML, reply_markup=reply_markup, protect_content=PROTECT_CONTENT)
            await asyncio.sleep(0.5)
        except FloodWait as e:
            await asyncio.sleep(e.x)
            await msg.copy(chat_id=message.from_user.id, caption=caption, parse_mode=ParseMode.HTML, reply_markup=reply_markup, protect_content=PROTECT_CONTENT)
        except: pass

@Bot.on_message(filters.command('help') & filters.private)
async def help_command(client: Client, message: Message):
    user_id = message.from_user.id
    if not await present_user(user_id):
        try: await add_user(user_id)
        except: pass
    text = message.text
    if len(text) > 7:
        try: base64_string = text.split(" ", 1)[1]
        except: return
        await process_link(client, message, base64_string)
    else:
        await message.reply_photo(photo=START_PIC, caption=HELP_TXT, reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🛡️ ᴀɴᴛɪ ɢᴄᴀꜱᴛ", callback_data="help_antigcast"),
             InlineKeyboardButton("📢 ᴛᴀɢ ᴀʟʟ", callback_data="help_tagall")],
            [InlineKeyboardButton("🚫 ᴀɴᴛɪ ꜱᴘᴀᴍ", callback_data="help_antispam"),
             InlineKeyboardButton("🔗 ꜰᴏʀᴄᴇ ꜱᴜʙ", callback_data="help_fsub")],
            [InlineKeyboardButton("🏠 ʜᴏᴍᴇ", callback_data="start"),
             InlineKeyboardButton("❌ ᴄʟᴏꜱᴇ", callback_data="close")]
        ]))

@Bot.on_message(filters.command('about') & filters.private)
async def about_command(client: Client, message: Message):
    user_id = message.from_user.id
    if not await present_user(user_id):
        try: await add_user(user_id)
        except: pass
    text = message.text
    if len(text) > 7:
        try: base64_string = text.split(" ", 1)[1]
        except: return
        await process_link(client, message, base64_string)
    else:
        await message.reply_photo(photo=START_PIC, caption=ABOUT_TXT, reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🏠 ʜᴏᴍᴇ", callback_data="start"),
             InlineKeyboardButton("❌ ᴄʟᴏꜱᴇ", callback_data="close")]
        ]))
