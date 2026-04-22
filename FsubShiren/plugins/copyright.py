import asyncio
import logging
from pyrogram import Client, filters
from pyrogram.types import Message
from pyrogram.enums import ChatMemberStatus, ParseMode, ChatType

from bot import Bot
from database.database import dbclient
from config import DB_NAME

logger = logging.getLogger(__name__)

cr_db = dbclient[DB_NAME]
cr_col = cr_db["copyright_settings"]
cr_channels_col = cr_db["copyright_channels"]

# ====================================================================
# HELPERS
# ====================================================================

async def is_group_admin(client, chat_id, user_id):
    try:
        member = await client.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except Exception:
        return False

async def is_bot_admin(client, chat_id):
    """Check if bot has admin (delete) permission in the group."""
    try:
        me = await client.get_me()
        member = await client.get_chat_member(chat_id, me.id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except Exception:
        return False

def get_cr_settings(chat_id):
    data = cr_col.find_one({"_id": chat_id})
    if not data:
        return {"enabled": False, "mode": "blacklist"}
    return data

def is_cr_on(chat_id):
    return get_cr_settings(chat_id).get("enabled", False)

def get_cr_mode(chat_id):
    return get_cr_settings(chat_id).get("mode", "blacklist")

def set_cr(chat_id, enabled):
    cr_col.update_one({"_id": chat_id}, {"$set": {"enabled": enabled}}, upsert=True)

def set_cr_mode(chat_id, mode):
    cr_col.update_one({"_id": chat_id}, {"$set": {"mode": mode}}, upsert=True)

def get_blacklisted_channels(chat_id):
    data = cr_channels_col.find_one({"_id": chat_id})
    return data.get("channels", []) if data else []

def add_cr_channel(chat_id, channel_id):
    cr_channels_col.update_one(
        {"_id": chat_id},
        {"$addToSet": {"channels": channel_id}},
        upsert=True
    )

def del_cr_channel(chat_id, channel_id):
    cr_channels_col.update_one({"_id": chat_id}, {"$pull": {"channels": channel_id}})


# ====================================================================
# COMMANDS
# ====================================================================

@Bot.on_message(filters.command("copyright") & filters.group)
async def toggle_copyright(client: Client, message: Message):
    chat_id = message.chat.id
    if not await is_group_admin(client, chat_id, message.from_user.id):
        await message.reply("\u26a0\ufe0f Command ini hanya untuk admin!")
        return
    if len(message.command) < 2:
        settings = get_cr_settings(chat_id)
        status = "\u2705 Aktif" if settings.get("enabled") else "\u274c Nonaktif"
        mode = settings.get("mode", "blacklist")
        mode_text = "Blacklist (channel tertentu)" if mode == "blacklist" else "All (semua forward)"
        await message.reply(
            f"\u00a9\ufe0f <b>Copyright Protection:</b> {status}\n"
            f"\ud83d\udccb <b>Mode:</b> {mode_text}\n\n"
            f"<code>/copyright on/off</code>\n"
            f"<code>/crmode blacklist/all</code>\n"
            f"<code>/addcr channel_id</code> atau reply forward\n"
            f"<code>/delcr channel_id</code>\n"
            f"<code>/listcr</code>",
            parse_mode=ParseMode.HTML
        )
        return
    action = message.command[1].lower()
    if action == "on":
        set_cr(chat_id, True)
        await message.reply("\u00a9\ufe0f <b>Copyright Protection diaktifkan!</b>", parse_mode=ParseMode.HTML)
    elif action == "off":
        set_cr(chat_id, False)
        await message.reply("\u00a9\ufe0f <b>Copyright Protection dinonaktifkan!</b>", parse_mode=ParseMode.HTML)
    else:
        await message.reply("\u26a0\ufe0f <code>/copyright on</code> atau <code>/copyright off</code>", parse_mode=ParseMode.HTML)


@Bot.on_message(filters.command("crmode") & filters.group)
async def set_mode(client: Client, message: Message):
    chat_id = message.chat.id
    if not await is_group_admin(client, chat_id, message.from_user.id):
        await message.reply("\u26a0\ufe0f Command ini hanya untuk admin!")
        return
    if len(message.command) < 2:
        await message.reply("\u26a0\ufe0f <code>/crmode blacklist</code> atau <code>/crmode all</code>", parse_mode=ParseMode.HTML)
        return
    mode = message.command[1].lower()
    if mode in ("blacklist", "all"):
        set_cr_mode(chat_id, mode)
        desc = "hanya channel yang di-blacklist" if mode == "blacklist" else "SEMUA forward dari channel"
        await message.reply(f"\u00a9\ufe0f <b>Mode diubah:</b> {desc} akan diblokir.", parse_mode=ParseMode.HTML)
    else:
        await message.reply("\u26a0\ufe0f Pilih: <code>blacklist</code> atau <code>all</code>", parse_mode=ParseMode.HTML)


@Bot.on_message(filters.command("addcr") & filters.group)
async def add_copyright(client: Client, message: Message):
    chat_id = message.chat.id
    if not await is_group_admin(client, chat_id, message.from_user.id):
        await message.reply("\u26a0\ufe0f Command ini hanya untuk admin!")
        return
    channel_id = None
    if message.reply_to_message and message.reply_to_message.forward_from_chat:
        channel_id = message.reply_to_message.forward_from_chat.id
    elif len(message.command) > 1:
        try:
            channel_id = int(message.command[1])
        except Exception:
            await message.reply("\u26a0\ufe0f ID channel tidak valid!", parse_mode=ParseMode.HTML)
            return
    if not channel_id:
        await message.reply("\u26a0\ufe0f Reply ke pesan forward atau ketik <code>/addcr channel_id</code>", parse_mode=ParseMode.HTML)
        return
    add_cr_channel(chat_id, channel_id)
    await message.reply(f"\u00a9\ufe0f <b>Channel <code>{channel_id}</code> ditambahkan ke blacklist!</b>", parse_mode=ParseMode.HTML)


@Bot.on_message(filters.command("delcr") & filters.group)
async def del_copyright(client: Client, message: Message):
    chat_id = message.chat.id
    if not await is_group_admin(client, chat_id, message.from_user.id):
        await message.reply("\u26a0\ufe0f Command ini hanya untuk admin!")
        return
    if len(message.command) < 2:
        await message.reply("\u26a0\ufe0f <code>/delcr channel_id</code>", parse_mode=ParseMode.HTML)
        return
    try:
        channel_id = int(message.command[1])
    except Exception:
        await message.reply("\u26a0\ufe0f ID tidak valid!")
        return
    del_cr_channel(chat_id, channel_id)
    await message.reply(f"\u00a9\ufe0f <b>Channel <code>{channel_id}</code> dihapus dari blacklist!</b>", parse_mode=ParseMode.HTML)


@Bot.on_message(filters.command("listcr") & filters.group)
async def list_copyright(client: Client, message: Message):
    chat_id = message.chat.id
    if not await is_group_admin(client, chat_id, message.from_user.id):
        await message.reply("\u26a0\ufe0f Command ini hanya untuk admin!")
        return
    channels = get_blacklisted_channels(chat_id)
    if not channels:
        await message.reply("\u00a9\ufe0f <b>Blacklist kosong.</b>\n<code>/addcr channel_id</code>", parse_mode=ParseMode.HTML)
        return
    clist = "\n".join([f"  \u2022 <code>{c}</code>" for c in channels])
    await message.reply(f"\u00a9\ufe0f <b>Copyright Blacklist ({len(channels)}):</b>\n{clist}", parse_mode=ParseMode.HTML)


# ====================================================================
# MAIN HANDLER — FIXED VERSION
# Fixes applied:
# 1. Detect ALL forward types (forward_from_chat, forward_from,
#    forward_sender_name, forward_date)
# 2. Handle from_user=None (channel auto-forwards / sender_chat)
# 3. Check bot admin permission before attempting delete
# 4. Proper error logging instead of bare except: pass
# ====================================================================

@Bot.on_message(filters.group & ~filters.service, group=5)
async def copyright_handler(client: Client, message: Message):
    # Basic checks
    if not message.chat:
        return
    chat_id = message.chat.id

    # Fast check: is copyright protection enabled?
    if not is_cr_on(chat_id):
        return

    # --- FIX #2: Handle from_user=None properly ---
    # When a channel posts to a linked group, from_user is None
    # and sender_chat is set instead. We need to handle both cases.
    if message.from_user:
        # Regular user message
        if message.from_user.is_bot:
            return
        if await is_group_admin(client, chat_id, message.from_user.id):
            return
    elif message.sender_chat:
        # Message from a channel or anonymous admin
        if message.sender_chat.id == chat_id:
            # Anonymous admin posting as group — skip
            return
        # Otherwise it could be a linked channel post — continue checking
    else:
        # No from_user and no sender_chat — skip
        return

    # --- FIX #1: Detect ALL forward types ---
    # forward_from_chat  → forward from channel (if channel allows it)
    # forward_from       → forward from user (if user allows it)
    # forward_sender_name → forward from user with hidden account
    # forward_date       → exists on ALL forwards (catches protected channels)
    is_forwarded = bool(
        message.forward_from_chat
        or message.forward_from
        or message.forward_sender_name
        or message.forward_date
    )

    if not is_forwarded:
        return

    # Determine if we should delete based on mode
    mode = get_cr_mode(chat_id)
    should_delete = False

    if mode == "all":
        # Delete ALL forwards regardless of source
        should_delete = True
    elif mode == "blacklist":
        # Only delete if the source channel is in blacklist
        forward_id = None
        if message.forward_from_chat:
            forward_id = message.forward_from_chat.id
        elif message.sender_chat and message.sender_chat.id != chat_id:
            # Linked channel auto-forward: sender_chat is the channel
            forward_id = message.sender_chat.id

        if forward_id:
            blacklisted = get_blacklisted_channels(chat_id)
            if forward_id in blacklisted:
                should_delete = True
        else:
            # Cannot determine source channel (privacy hidden)
            # In blacklist mode, we skip unknown sources
            pass

    if should_delete:
        # --- FIX #3: Check bot has admin permission before deleting ---
        if not await is_bot_admin(client, chat_id):
            logger.warning(f"Copyright: Bot is not admin in chat {chat_id}, cannot delete")
            return

        try:
            await message.delete()

            # Build informative notification
            source_name = "Unknown"
            if message.forward_from_chat:
                source_name = message.forward_from_chat.title or str(message.forward_from_chat.id)
            elif message.forward_from:
                fn = message.forward_from.first_name or ""
                ln = message.forward_from.last_name or ""
                source_name = f"{fn} {ln}".strip() or "User"
            elif message.forward_sender_name:
                source_name = message.forward_sender_name

            user_mention = message.from_user.mention if message.from_user else "Channel"

            await client.send_message(chat_id,
                f"\u00a9\ufe0f <b>Forward terdeteksi!</b>\n"
                f"Pesan forward dari <b>{source_name}</b> oleh {user_mention} dihapus.",
                parse_mode=ParseMode.HTML)

        # --- FIX #4: Proper error logging instead of silent pass ---
        except Exception as e:
            logger.warning(f"Copyright delete failed in chat {chat_id}: {e}")
