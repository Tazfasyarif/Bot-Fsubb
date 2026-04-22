# Group Tracker Plugin - v13.4 FIXED
# Auto-track groups where bot is a member
# v13.4 FIX: Cache bot ID to avoid FloodWait from repeated get_me() calls

import asyncio
import logging
from pyrogram import Client, filters
from pyrogram.types import Message, ChatMemberUpdated
from pyrogram.enums import ChatMemberStatus, ChatType
from pyrogram.errors import FloodWait

from bot import Bot
from database.database import add_group, del_group, present_group

_log = logging.getLogger("group_tracker")
_bot_id = None  # v13.4: Cached bot ID - only fetched once


async def _get_bot_id(client):
    """Get bot ID with caching. Only calls API once."""
    global _bot_id
    if _bot_id is None:
        try:
            me = await client.get_me()
            _bot_id = me.id
            _log.info(f"Bot ID cached: {_bot_id}")
        except FloodWait as e:
            _log.warning(f"FloodWait {e.value}s on get_me(), waiting...")
            await asyncio.sleep(e.value)
            me = await client.get_me()
            _bot_id = me.id
        except Exception as e:
            _log.error(f"Failed to get bot ID: {e}")
            return None
    return _bot_id


# ====== Track when bot is added/removed from group ======

@Bot.on_chat_member_updated()
async def track_bot_status(client: Client, update: ChatMemberUpdated):
    """Track when bot is added to or removed from a group."""
    if not update.new_chat_member:
        return
    
    # v13.4 FIX: Use cached bot ID instead of calling get_me() every time
    bot_id = await _get_bot_id(client)
    if bot_id is None:
        return
    
    if update.new_chat_member.user.id != bot_id:
        return
    
    chat = update.chat
    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return
    
    new_status = update.new_chat_member.status
    
    try:
        # Bot was added or promoted
        if new_status in (ChatMemberStatus.MEMBER, ChatMemberStatus.ADMINISTRATOR):
            if not await present_group(chat.id):
                await add_group(chat.id, chat.title or "")
                _log.info(f"Group tracked: {chat.title} ({chat.id})")
        
        # Bot was removed/banned/left
        elif new_status in (ChatMemberStatus.LEFT, ChatMemberStatus.BANNED):
            await del_group(chat.id)
            _log.info(f"Group removed: {chat.title} ({chat.id})")
    except Exception as e:
        _log.error(f"track_bot_status error: {e}")


# ====== Auto-track from group messages (catch groups not yet tracked) ======

@Bot.on_message(filters.group & ~filters.service, group=10)
async def auto_track_group(client: Client, message: Message):
    """Auto-register group when any message is received."""
    if not message.chat:
        return
    
    chat = message.chat
    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return
    
    try:
        if not await present_group(chat.id):
            await add_group(chat.id, chat.title or "")
    except Exception as e:
        _log.error(f"auto_track_group error: {e}")
