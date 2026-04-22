import base64
import re
import asyncio
import logging
from pyrogram import filters
from pyrogram.enums import ChatMemberStatus
from config import FSUB_START_CHANNELS, FSUB_LINK_CHANNELS, ADMINS
from pyrogram.errors.exceptions.bad_request_400 import UserNotParticipant
from pyrogram.errors import FloodWait

_log = logging.getLogger("helper_func")

ALLOWED_STATUS = (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.MEMBER, ChatMemberStatus.RESTRICTED)


async def check_subscription(client, user_id, channels):
    """Check if user is subscribed to all channels in the list."""
    if not channels:
        return True
    if user_id in ADMINS:
        return True
    for channel_id in channels:
        try:
            member = await client.get_chat_member(chat_id=channel_id, user_id=user_id)
        except UserNotParticipant:
            return False
        except Exception as e:
            _log.error(f"FSUB check error for channel {channel_id}, user {user_id}: {e}")
            return False
        if member.status not in ALLOWED_STATUS:
            return False
    return True


async def is_subscribed_start(client, user_id):
    return await check_subscription(client, user_id, FSUB_START_CHANNELS)


async def is_subscribed_link(client, user_id):
    return await check_subscription(client, user_id, FSUB_LINK_CHANNELS)


def build_fsub_buttons(invitelinks, channels):
    buttons = []
    row = []
    for idx, channel_id in enumerate(channels):
        if channel_id in invitelinks:
            row.append(invitelinks[channel_id])
            if len(row) == 2:
                buttons.append(row)
                row = []
    if row:
        buttons.append(row)
    return buttons


async def encode(string):
    string_bytes = string.encode("ascii")
    base64_bytes = base64.urlsafe_b64encode(string_bytes)
    base64_string = (base64_bytes.decode("ascii")).strip("=")
    return base64_string

async def decode(base64_string):
    base64_string = base64_string.strip("=")
    base64_bytes = (base64_string + "=" * (-len(base64_string) % 4)).encode("ascii")
    string_bytes = base64.urlsafe_b64decode(base64_bytes)
    string = string_bytes.decode("ascii")
    return string

async def get_messages(client, message_ids):
    """Fetch messages from DB channel.
    v13 FIX: Proper error handling + filter empty/deleted messages."""
    messages = []
    total_messages = 0
    while total_messages != len(message_ids):
        temb_ids = message_ids[total_messages:total_messages+200]
        msgs = []  # v13 FIX: Initialize to empty list to prevent NameError
        try:
            msgs = await client.get_messages(
                chat_id=client.db_channel.id,
                message_ids=temb_ids
            )
        except FloodWait as e:
            await asyncio.sleep(e.x)
            try:
                msgs = await client.get_messages(
                    chat_id=client.db_channel.id,
                    message_ids=temb_ids
                )
            except Exception as e2:
                _log.error(f"get_messages retry failed: {e2}")
        except Exception as e:
            _log.error(f"get_messages error: {e}")
        
        total_messages += len(temb_ids)
        
        # v13 FIX: Filter out empty/deleted messages
        if isinstance(msgs, list):
            for m in msgs:
                if m and not getattr(m, 'empty', False):
                    messages.append(m)
        elif msgs and not getattr(msgs, 'empty', False):
            # Single message returned (not a list)
            messages.append(msgs)
    
    return messages

async def get_message_id(client, message):
    """v13.4: Uses forward_origin (new API) with fallback to deprecated API."""
    # Try new forward_origin API first
    fwd_origin = getattr(message, "forward_origin", None)
    if fwd_origin:
        # New API: forward_origin.chat.sender_chat for channel forwards
        origin_chat = getattr(fwd_origin, "chat", None)
        sender_chat = getattr(origin_chat, "sender_chat", None) if origin_chat else None
        if sender_chat:
            if sender_chat.id == client.db_channel.id:
                return getattr(fwd_origin, "message_id", 0) or 0
            else:
                return 0
        # If sender_user_name exists, it's a hidden forward
        if getattr(fwd_origin, "sender_user_name", None):
            return 0
    else:
        # Fallback: deprecated API (for older Pyrogram versions)
        try:
            fwd_chat = getattr(message, "forward_from_chat", None)
            if fwd_chat:
                if fwd_chat.id == client.db_channel.id:
                    return getattr(message, "forward_from_message_id", 0) or 0
                else:
                    return 0
        except Exception:
            pass
        try:
            if getattr(message, "forward_sender_name", None):
                return 0
        except Exception:
            pass

    # Parse from text link
    if message.text:
        pattern = r"https://t.me/(?:c/)?(.*)/(\d+)"
        matches = re.match(pattern, message.text)
        if not matches:
            return 0
        channel_id = matches.group(1)
        msg_id = int(matches.group(2))
        if channel_id.isdigit():
            if f"-100{channel_id}" == str(client.db_channel.id):
                return msg_id
        else:
            if channel_id == client.db_channel.username:
                return msg_id
    return 0

def get_readable_time(seconds: int) -> str:
    count = 0
    up_time = ""
    time_list = []
    time_suffix_list = ["s", "m", "h", "days"]
    while count < 4:
        count += 1
        remainder, result = divmod(seconds, 60) if count < 3 else divmod(seconds, 24)
        if seconds == 0 and remainder == 0:
            break
        time_list.append(int(result))
        seconds = int(remainder)
    hmm = len(time_list)
    for x in range(hmm):
        time_list[x] = str(time_list[x]) + time_suffix_list[x]
    if len(time_list) == 4:
        up_time += f"{time_list.pop()}, "
    time_list.reverse()
    up_time += ":".join(time_list)
    return up_time
