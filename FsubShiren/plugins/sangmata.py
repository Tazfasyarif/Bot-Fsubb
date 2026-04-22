import asyncio
import logging
from pyrogram import Client, filters
from pyrogram.types import Message
from pyrogram.enums import ParseMode

from bot import Bot
from database.database import dbclient
from config import DB_NAME

_log = logging.getLogger("sangmata")

sangmata_db = dbclient[DB_NAME]
sangmata_col = sangmata_db["sangmata_users"]
sangmata_settings = sangmata_db["sangmata_settings"]  # v13: Per-group toggle

# ====== ASYNC HELPERS (v13 FIXED: non-blocking MongoDB) ======

async def get_stored_user(user_id):
    """Get stored user data from DB (async, non-blocking)."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, lambda: sangmata_col.find_one({"_id": user_id}))

async def store_user(user_id, first_name, last_name, username, photo_id):
    """Store/update user data in DB (async, non-blocking)."""
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, lambda: sangmata_col.update_one(
        {"_id": user_id},
        {"$set": {
            "first_name": first_name or "",
            "last_name": last_name or "",
            "username": username or "",
            "photo_id": photo_id or ""
        }},
        upsert=True
    ))

async def is_sangmata_enabled(chat_id):
    """Check if sangmata is enabled for this group. Default: enabled."""
    loop = asyncio.get_running_loop()
    doc = await loop.run_in_executor(None, lambda: sangmata_settings.find_one({"_id": chat_id}))
    if doc is None:
        return True  # Default enabled
    return doc.get("enabled", True)

async def set_sangmata(chat_id, enabled):
    """Enable/disable sangmata for a group."""
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, lambda: sangmata_settings.update_one(
        {"_id": chat_id},
        {"$set": {"enabled": enabled}},
        upsert=True
    ))


def build_full_name(first_name, last_name):
    """Build full name from first + last."""
    name = first_name or ""
    if last_name:
        name += f" {last_name}"
    return name.strip() or "Unknown"


# ====== ON/OFF COMMAND ======

@Bot.on_message(filters.group & filters.command("sangmata"))
async def sangmata_toggle(client: Client, message: Message):
    """Toggle sangmata on/off per group. Admin only."""
    # Check if user is admin
    try:
        member = await client.get_chat_member(message.chat.id, message.from_user.id)
        if member.status.value not in ("administrator", "creator"):
            return
    except Exception:
        return

    args = message.text.split()
    if len(args) < 2:
        enabled = await is_sangmata_enabled(message.chat.id)
        status = "\u2705 ON" if enabled else "\u274c OFF"
        await message.reply(
            f"<blockquote>\U0001f441 <b>SangMata Status: {status}</b>\n\n"
            f"Gunakan <code>/sangmata on</code> atau <code>/sangmata off</code></blockquote>",
            parse_mode=ParseMode.HTML
        )
        return

    cmd = args[1].lower()
    if cmd == "on":
        await set_sangmata(message.chat.id, True)
        await message.reply(
            "<blockquote>\u2705 <b>SangMata diaktifkan!</b>\n"
            "Bot akan mendeteksi perubahan nama, username, dan foto profil.</blockquote>",
            parse_mode=ParseMode.HTML
        )
    elif cmd == "off":
        await set_sangmata(message.chat.id, False)
        await message.reply(
            "<blockquote>\u274c <b>SangMata dinonaktifkan!</b></blockquote>",
            parse_mode=ParseMode.HTML
        )
    else:
        await message.reply(
            "<blockquote>\u26a0\ufe0f Gunakan <code>/sangmata on</code> atau <code>/sangmata off</code></blockquote>",
            parse_mode=ParseMode.HTML
        )


# ====== SANG MATA HANDLER (v13 FIXED) ======

@Bot.on_message(filters.group & ~filters.service, group=8)  # v13.2: was group=2 (conflicted with antispam)
async def sangmata_handler(client: Client, message: Message):
    if not message.from_user:
        return

    try:
        # Check if sangmata is enabled for this group
        if not await is_sangmata_enabled(message.chat.id):
            return

        user = message.from_user
        user_id = user.id
        chat_id = message.chat.id

        # Current user info
        cur_first = user.first_name or ""
        cur_last = user.last_name or ""
        cur_username = user.username or ""
        cur_photo = ""
        if user.photo:
            cur_photo = user.photo.big_file_id or ""

        # Get stored data (async, non-blocking)
        stored = await get_stored_user(user_id)

        if not stored:
            # First time seeing this user - just store, no notification
            await store_user(user_id, cur_first, cur_last, cur_username, cur_photo)
            return

        # Compare and detect changes
        changes = []

        old_first = stored.get("first_name", "")
        old_last = stored.get("last_name", "")
        old_username = stored.get("username", "")
        old_photo = stored.get("photo_id", "")

        old_name = build_full_name(old_first, old_last)
        new_name = build_full_name(cur_first, cur_last)

        # Check name change
        if old_first != cur_first or old_last != cur_last:
            changes.append(
                f"\U0001f4db <b>Name changed</b>\n"
                f"From: <b>{old_name}</b>\n"
                f"To: <b>{new_name}</b>"
            )

        # Check username change
        if old_username != cur_username:
            old_uname = f"@{old_username}" if old_username else "<i>none</i>"
            new_uname = f"@{cur_username}" if cur_username else "<i>none</i>"
            changes.append(
                f"\U0001f464 <b>Username changed</b>\n"
                f"From: <b>{old_uname}</b>\n"
                f"To: <b>{new_uname}</b>"
            )

        # Check photo change
        if old_photo != cur_photo:
            if cur_photo and old_photo:
                changes.append("\U0001f5bc <b>Profile photo changed</b>")
            elif cur_photo and not old_photo:
                changes.append("\U0001f5bc <b>Profile photo added</b>")
            elif not cur_photo and old_photo:
                changes.append("\U0001f5bc <b>Profile photo removed</b>")

        # Send notification if any changes detected
        if changes:
            # Update stored data FIRST (so we don't double-notify)
            await store_user(user_id, cur_first, cur_last, cur_username, cur_photo)

            user_link = f'<a href="tg://user?id={user_id}">{new_name}</a>'
            changes_text = "\n\n".join(changes)
            text = (
                f"<blockquote>\U0001f441 <b>SangMata</b>\n\n"
                f"User {user_link} (ID: <code>{user_id}</code>)\n\n"
                f"{changes_text}</blockquote>"
            )

            try:
                await client.send_message(
                    chat_id=chat_id,
                    text=text,
                    parse_mode=ParseMode.HTML,
                    disable_web_page_preview=True
                )
            except Exception as e:
                _log.warning(f"SangMata send failed in {chat_id}: {e}")
        else:
            # No changes, but still update photo_id in case it changed (Telegram regenerates file IDs)
            if old_photo != cur_photo and not changes:
                await store_user(user_id, cur_first, cur_last, cur_username, cur_photo)

    except Exception as e:
        _log.error(f"SangMata handler error: {e}")
