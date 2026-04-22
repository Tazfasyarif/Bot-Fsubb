import asyncio
import logging
import random
import traceback
from datetime import datetime, timedelta

from pyrogram import enums, filters
from pyrogram.enums import ChatMembersFilter, ChatMemberStatus, ParseMode
from pyrogram.errors import FloodWait
from pyrogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from bot import Bot

logger = logging.getLogger(__name__)



# === Safe attribute access (handles both Pyrogram objects and raw dicts) ===
def _get_attr(obj, attr, default=None):
    """Safely get attribute from object or dict."""
    if isinstance(obj, dict):
        return obj.get(attr, default)
    return getattr(obj, attr, default)

def _get_msg_id(msg):
    """Get message ID from Pyrogram Message object or raw API dict."""
    if msg is None:
        return None
    if isinstance(msg, dict):
        # Raw API: {"result": {"message_id": 123}} or {"message_id": 123}
        result = msg.get("result", msg)
        if isinstance(result, dict):
            return result.get("message_id") or result.get("id")
        return None
    return getattr(msg, "id", None) or getattr(msg, "message_id", None)

def _safe_user(member):
    """Extract user data safely from ChatMember (object or dict)."""
    if isinstance(member, dict):
        user = member.get("user", member)
    else:
        user = getattr(member, "user", member)
    
    class SafeUser:
        pass
    
    u = SafeUser()
    if isinstance(user, dict):
        u.id = user.get("id", 0)
        u.is_bot = user.get("is_bot", False)
        u.is_deleted = user.get("is_deleted", False)
        u.first_name = user.get("first_name", "")
        u.last_name = user.get("last_name", "")
        u.mention = user.get("mention", u.first_name)
    else:
        u.id = getattr(user, "id", 0)
        u.is_bot = getattr(user, "is_bot", False)
        u.is_deleted = getattr(user, "is_deleted", False)
        u.first_name = getattr(user, "first_name", "")
        u.last_name = getattr(user, "last_name", "")
        u.mention = getattr(user, "mention", u.first_name)
    return u

active_tasks = {}
admins_tasks = {}
mention_messages = {}

DURATION_OPTIONS = {
    "3": 3,
    "5": 5,
    "10": 10,
    "30": 30,
    "60": 60,
    "0": None,  # bebas / unlimited
}

DURATION_LABELS = {
    "3": "3 Menit",
    "5": "5 Menit",
    "10": "10 Menit",
    "30": "30 Menit",
    "60": "60 Menit",
    "0": "Bebas ♾️",
}


def random_emoji():
    emojis = "🍦 🎈 🎸 🌼 🌳 🚀 🎩 📷 💡 🏄‍♂️ 🎹 🚲 🍕 🌟 🎨 📚 🚁 🎮 🍔 🍉 🎉 🎵 🌸 🌈 🏝️ 🌞 🎢 🚗 🎭 🍩 🎲 📱 🏖️ 🛸 🧩 🚢 🎠 🏰 🎯 🥳 🎰 🛒 🧸 🛺 🧊 🛷 🦩 🎡 🎣 🏹 🧁 🥨 🎻 🎺 🥁 🛹".split(
        " "
    )
    return random.choice(emojis)


async def is_admin(client, chat_id, user_id):
    """Check if user is admin in the chat."""
    try:
        member = await client.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except Exception:
        return False



async def is_bot_admin(client, chat_id):
    """Check if the bot itself is admin in the chat."""
    try:
        me = await client.get_me()
        bot_member = await client.get_chat_member(chat_id, me.id)
        return bot_member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except Exception:
        return False

async def delete_mention_messages(client, chat_id):
    """Tunggu 10 menit lalu hapus semua pesan tagall"""
    if chat_id in mention_messages and mention_messages[chat_id]:
        try:
            await asyncio.sleep(600)  # 10 menit
            message_ids = mention_messages[chat_id]
            for i in range(0, len(message_ids), 100):
                batch = message_ids[i : i + 100]
                await client.delete_messages(chat_id, batch)
            mention_messages[chat_id] = []
            logger.info(f"Deleted {len(message_ids)} mention messages in chat {chat_id}")
        except Exception:
            pass


async def send_completion_message(client, chat_id, admin_name, duration_label, total_tagged):
    """Kirim pesan selesai tagall, lalu hapus otomatis setelah 1 menit"""
    text = (
        f"✅ <b>Tagall Selesai!</b>\n\n"
        f"👤 <b>Admin:</b> {admin_name}\n"
        f"⏱ <b>Durasi:</b> {duration_label}\n"
        f"👥 <b>Total Ditag:</b> {total_tagged} member\n\n"
        f"🗑 <i>Pesan ini akan dihapus dalam 10 menit.</i>\n\n"
        f"@groupdanbotgratis"
    )
    msg = await client.send_message(chat_id, text, parse_mode=ParseMode.HTML)
    await asyncio.sleep(600)  # 10 menit
    try:
        msg_id = _get_msg_id(msg)
        if msg_id:
            await client.delete_messages(chat_id, msg_id)
        elif hasattr(msg, 'delete'):
            await msg.delete()
    except Exception:
        pass


def build_duration_keyboard(chat_id):
    """Buat tombol pilihan durasi + tombol batal"""
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("⏱ 3 Menit", callback_data=f"tagdur {chat_id} 3"),
                InlineKeyboardButton("⏱ 5 Menit", callback_data=f"tagdur {chat_id} 5"),
            ],
            [
                InlineKeyboardButton("⏱ 10 Menit", callback_data=f"tagdur {chat_id} 10"),
                InlineKeyboardButton("⏱ 30 Menit", callback_data=f"tagdur {chat_id} 30"),
            ],
            [
                InlineKeyboardButton("⏱ 60 Menit", callback_data=f"tagdur {chat_id} 60"),
                InlineKeyboardButton("♾️ Bebas", callback_data=f"tagdur {chat_id} 0"),
            ],
            [
                InlineKeyboardButton("❌ Batal", callback_data=f"tagcancel {chat_id}"),
            ],
        ]
    )


# ───────────────────────────────────────────────────────────────
# CALLBACK: Tombol Batal saat pilih durasi
# ───────────────────────────────────────────────────────────────
@Bot.on_callback_query(filters.regex(r"^tagcancel "))
async def tagcancel_callback(client, callback_query):
    data = callback_query.data.split()
    if len(data) < 2:
        return await callback_query.answer("Data tidak valid.", show_alert=True)
    chat_id = int(data[1])
    if not await is_admin(client, chat_id, callback_query.from_user.id):
        return await callback_query.answer("⚠️ Hanya admin!", show_alert=True)
    active_tasks.pop(f"{chat_id}_pending", None)
    await callback_query.answer("❌ Tagall dibatalkan.", show_alert=False)
    await callback_query.message.edit(
        "❌ <b>Tagall dibatalkan.</b>",
        parse_mode=ParseMode.HTML,
    )


# ───────────────────────────────────────────────────────────────
# CALLBACK: Pilih durasi lalu mulai tagall
# ───────────────────────────────────────────────────────────────
@Bot.on_callback_query(filters.regex(r"^tagdur "))
async def tagdur_callback(client, callback_query):
    data = callback_query.data.split()
    if len(data) < 3:
        return await callback_query.answer("Data tidak valid.", show_alert=True)

    chat_id = int(data[1])
    duration_key = data[2]

    if not await is_admin(client, chat_id, callback_query.from_user.id):
        return await callback_query.answer("⚠️ Hanya admin!", show_alert=True)

    if active_tasks.get(chat_id):
        return await callback_query.answer("❌ Tagall sudah berjalan!", show_alert=True)

    duration_minutes = DURATION_OPTIONS.get(duration_key)
    duration_label = DURATION_LABELS.get(duration_key, "?")

    pending = active_tasks.get(f"{chat_id}_pending")
    if not pending:
        return await callback_query.answer("❌ Sesi expired, jalankan ulang /utag.", show_alert=True)

    text = pending.get("text")
    replied_msg = pending.get("replied")
    admin_name = pending.get("admin_name", "Admin")
    message = pending.get("message")

    await callback_query.message.edit(
        f"🔔 <b>Tagall dimulai!</b>\n"
        f"👤 Admin: <b>{admin_name}</b>\n"
        f"⏱ Durasi: <b>{duration_label}</b>\n\n"
        f"Ketik /cancel untuk menghentikan.",
        parse_mode=ParseMode.HTML,
    )

    active_tasks[chat_id] = True
    mention_messages[chat_id] = []

    asyncio.create_task(
        run_tagall(
            client,
            message,
            chat_id,
            text,
            replied_msg,
            duration_minutes,
            duration_label,
            admin_name,
        )
    )
    await callback_query.answer(f"✅ Tagall {duration_label} dimulai!", show_alert=False)


# ───────────────────────────────────────────────────────────────
# COMMAND: /utag /all /tagall  →  tampilkan pilihan durasi
# ───────────────────────────────────────────────────────────────
@Bot.on_message(
    filters.command(["utag", "all", "tagall", "mentionall", "allmention"], prefixes=["/", "@"])
    & filters.group
)
async def tagall_cmd(client, message):
    chat_id = message.chat.id
    user_id = message.from_user.id

    # Admin check
    if not await is_admin(client, chat_id, user_id):
        await message.reply("⚠️ ʜᴀɴʏᴀ ᴀᴅᴍɪɴ ɢʀᴏᴜᴘ ʏᴀɴɢ ʙɪꜱᴀ ᴍᴇɴɢɢᴜɴᴀᴋᴀɴ ᴄᴏᴍᴍᴀɴᴅ ɪɴɪ!")
        return

    # Bot admin check
    if not await is_bot_admin(client, chat_id):
        await message.reply(
            "<blockquote>⚠️ <b>ʙᴏᴛ ʙᴇʟᴜᴍ ᴍᴇɴᴊᴀᴅɪ ᴀᴅᴍɪɴ!</b>\n\nᴊᴀᴅɪᴋᴀɴ ʙᴏᴛ ꜱᴇʙᴀɢᴀɪ ᴀᴅᴍɪɴ ᴅɪ ɢʀᴏᴜᴘ ɪɴɪ "
            "\nᴛᴇʀʟᴇʙɪʜ ᴅᴀʜᴜʟᴜ ꜱᴇʙᴇʟᴜᴍ ᴍᴇɴɢɢᴜɴᴀᴋᴀɴ <code>/tagall</code></blockquote>",
            parse_mode=ParseMode.HTML)
        return

    proses = await message.reply_text(
        "<b>Please wait ...</b>",
        parse_mode=ParseMode.HTML,
    )
    replied = message.reply_to_message

    if active_tasks.get(chat_id):
        return await proses.edit_text(
            "❌ Tagall sudah berjalan. Ketik /cancel untuk menghentikan.",
            parse_mode=ParseMode.HTML,
        )

    text = None
    if len(message.command) >= 2:
        text = message.text.split(maxsplit=1)[1]
    elif replied:
        text = replied.text or replied.caption

    if not text:
        return await proses.edit_text(
            "<b>Balas pesan atau sertakan teks!</b>",
            parse_mode=ParseMode.HTML,
        )

    sender = message.from_user
    admin_name = sender.first_name or ""
    if sender.last_name:
        admin_name += f" {sender.last_name}"

    active_tasks[f"{chat_id}_pending"] = {
        "text": text,
        "replied": replied,
        "admin_name": admin_name,
        "message": message,
    }

    keyboard = build_duration_keyboard(chat_id)
    await proses.edit_text(
        f"⏱ <b>Pilih Durasi Tagall</b>\n\n"
        f"👤 Admin: <b>{admin_name}</b>\n"
        f"📝 Teks: <code>{text[:50]}{'...' if len(text) > 50 else ''}</code>",
        reply_markup=keyboard,
        parse_mode=ParseMode.HTML,
    )


# ───────────────────────────────────────────────────────────────
# CORE: Jalankan tagall
# ───────────────────────────────────────────────────────────────
async def run_tagall(
    client,
    message,
    chat_id,
    text,
    replied,
    duration_minutes,
    duration_label,
    admin_name,
):
    total_tagged = 0
    try:
        members = []
        async for member in client.get_chat_members(chat_id):
            if not active_tasks.get(chat_id):
                break
            user = _safe_user(member)
            if not user.is_bot and not user.is_deleted:
                members.append(user)

        chunk_size = 10
        end_time = (
            datetime.now() + timedelta(minutes=duration_minutes)
            if duration_minutes
            else None
        )

        while members:
            if not active_tasks.get(chat_id):
                break
            if end_time and datetime.now() >= end_time:
                await client.send_message(
                    chat_id,
                    f"⏰ <b>Waktu tagall {duration_label} telah habis dan dihentikan otomatis.</b>\n\n"
                    f"<blockquote>@groupdanbotgratis</blockquote>",
                    parse_mode=ParseMode.HTML,
                )
                break

            chunk = members[:chunk_size]
            members = members[chunk_size:]

            # FIX: Gunakan HTML mention, bukan Markdown
            mentions = " ".join(
                f'<a href="tg://user?id={_get_attr(user, "id", 0)}">{random_emoji()}</a>' for user in chunk
            )
            main_text = (replied.text or replied.caption) if replied else text

            # Format: judul grup, lalu blockquote expandable (teks + mentions), lalu blockquote @groupdanbotgratis
            final_text = (
                f"<b>{message.chat.title}</b>\n\n"
                f"<blockquote>{main_text}\n\n"
                f"{mentions}</blockquote>\n\n"
                f"<blockquote>@groupdanbotgratis</blockquote>"
            )

            buttons_stop = InlineKeyboardMarkup(
                [[InlineKeyboardButton("🔴 Stop Utag", callback_data=f"stoptag {chat_id}")]]
            )
            sent_message = None

            try:
                if replied and replied.media and replied.media != enums.MessageMediaType.WEB_PAGE_PREVIEW:
                    if replied.photo:
                        sent_message = await client.send_photo(
                            chat_id,
                            replied.photo.file_id,
                            caption=final_text,
                            reply_markup=buttons_stop,
                            parse_mode=ParseMode.HTML,
                        )
                    elif replied.video:
                        sent_message = await client.send_video(
                            chat_id,
                            replied.video.file_id,
                            caption=final_text,
                            reply_markup=buttons_stop,
                            parse_mode=ParseMode.HTML,
                        )
                    else:
                        sent_message = await client.send_message(
                            chat_id,
                            final_text,
                            reply_markup=buttons_stop,
                            parse_mode=ParseMode.HTML,
                        )
                else:
                    sent_message = await client.send_message(
                        chat_id,
                        final_text,
                        reply_markup=buttons_stop,
                        parse_mode=ParseMode.HTML,
                    )
            except FloodWait as e:
                await asyncio.sleep(e.value)
                continue

            if sent_message:
                msg_id = _get_msg_id(sent_message)
                if msg_id:
                    mention_messages[chat_id].append(msg_id)
                total_tagged += len(chunk)

            await asyncio.sleep(4)

    except FloodWait as e:
        await asyncio.sleep(e.value)
    except Exception as e:
        logger.error(traceback.format_exc())
        try:
            await message.reply_text(f"❌ Error tagall: {str(e)}")
        except Exception:
            pass
    finally:
        active_tasks.pop(chat_id, None)
        active_tasks.pop(f"{chat_id}_pending", None)
        # Kirim pesan selesai + hapus pesan mention secara paralel (keduanya tunggu 1 menit)
        await asyncio.gather(
            send_completion_message(client, chat_id, admin_name, duration_label, total_tagged),
            delete_mention_messages(client, chat_id),
        )


# ───────────────────────────────────────────────────────────────
# CALLBACK: Tombol Stop inline
# ───────────────────────────────────────────────────────────────
@Bot.on_callback_query(filters.regex(r"^stoptag "))
async def stoptag_callback(client, callback_query):
    data = callback_query.data.split()
    if len(data) < 2:
        return await callback_query.answer("Data tidak valid.", show_alert=True)
    chat_id = int(data[1])
    if not await is_admin(client, chat_id, callback_query.from_user.id):
        return await callback_query.answer("⚠️ Hanya admin!", show_alert=True)
    if active_tasks.pop(chat_id, None):
        await callback_query.answer("✅ Tagall dihentikan!", show_alert=True)
        await callback_query.message.edit(
            "🔴 <b>Tagall telah dihentikan.</b>\n\n<blockquote>@groupdanbotgratis</blockquote>",
            parse_mode=ParseMode.HTML,
        )
    else:
        await callback_query.answer("⚠️ Tidak ada tagall yang berjalan.", show_alert=True)


# ───────────────────────────────────────────────────────────────
# COMMAND: /cancel
# ───────────────────────────────────────────────────────────────
@Bot.on_message(
    filters.command(
        ["stopmention", "cancel", "cancelmention", "offmention", "mentionoff", "cancelall", "stoptag"],
        prefixes=["/", "@"],
    )
    & filters.group
)
async def cancel_tagall(client, message):
    chat_id = message.chat.id
    user_id = message.from_user.id

    # Admin check
    if not await is_admin(client, chat_id, user_id):
        await message.reply("⚠️ ʜᴀɴʏᴀ ᴀᴅᴍɪɴ ɢʀᴏᴜᴘ ʏᴀɴɢ ʙɪꜱᴀ ᴍᴇɴɢɢᴜɴᴀᴋᴀɴ ᴄᴏᴍᴍᴀɴᴅ ɪɴɪ!")
        return
    if active_tasks.pop(chat_id, None):
        active_tasks.pop(f"{chat_id}_pending", None)
        return await message.reply_text(
            "✅ <b>Tagall dibatalkan!</b>",
            parse_mode=ParseMode.HTML,
        )
    elif admins_tasks.pop(chat_id, None):
        return await message.reply_text(
            "✅ <b>Tagall admin dibatalkan!</b>",
            parse_mode=ParseMode.HTML,
        )
    else:
        return await message.reply_text(
            "⚠️ <b>Tidak ada tagall yang berjalan.</b>",
            parse_mode=ParseMode.HTML,
        )


# ───────────────────────────────────────────────────────────────
# COMMAND: /tagadmins
# ───────────────────────────────────────────────────────────────
@Bot.on_message(
    filters.command(["tagadmins", "admin", "admins"], prefixes=["/", "@"])
    & filters.group
)
async def tagadmins_cmd(client, message):
    chat_id = message.chat.id
    user_id = message.from_user.id

    # Admin check
    if not await is_admin(client, chat_id, user_id):
        await message.reply("⚠️ ʜᴀɴʏᴀ ᴀᴅᴍɪɴ ɢʀᴏᴜᴘ ʏᴀɴɢ ʙɪꜱᴀ ᴍᴇɴɢɢᴜɴᴀᴋᴀɴ ᴄᴏᴍᴍᴀɴᴅ ɪɴɪ!")
        return

    # Bot admin check
    if not await is_bot_admin(client, chat_id):
        await message.reply(
            "<blockquote>⚠️ <b>ʙᴏᴛ ʙᴇʟᴜᴍ ᴍᴇɴᴊᴀᴅɪ ᴀᴅᴍɪɴ!</b>\n\nᴊᴀᴅɪᴋᴀɴ ʙᴏᴛ ꜱᴇʙᴀɢᴀɪ ᴀᴅᴍɪɴ ᴅɪ ɢʀᴏᴜᴘ ɪɴɪ "
            "\nᴛᴇʀʟᴇʙɪʜ ᴅᴀʜᴜʟᴜ ꜱᴇʙᴇʟᴜᴍ ᴍᴇɴɢɢᴜɴᴀᴋᴀɴ <code>/tagadmins</code></blockquote>",
            parse_mode=ParseMode.HTML)
        return

    proses = await message.reply_text(
        "<b>Please wait ...</b>",
        parse_mode=ParseMode.HTML,
    )
    replied = message.reply_to_message

    if admins_tasks.get(chat_id):
        return await proses.edit_text(
            "❌ Mention sudah berjalan. Ketik /cancel untuk menghentikan.",
            parse_mode=ParseMode.HTML,
        )

    text = None
    if len(message.command) >= 2:
        text = message.text.split(maxsplit=1)[1]
    elif replied:
        text = replied.text or replied.caption

    if not text:
        return await proses.edit_text(
            "<b>Balas pesan atau sertakan teks!</b>",
            parse_mode=ParseMode.HTML,
        )

    sender = message.from_user
    admin_name = sender.first_name or ""
    if sender.last_name:
        admin_name += f" {sender.last_name}"

    await proses.edit_text(
        "🔔 Mention admin berjalan. Ketik /cancel untuk menghentikan.",
        parse_mode=ParseMode.HTML,
    )
    admins_tasks[chat_id] = True
    usernum = 0
    usertxt = ""
    total_tagged = 0

    try:
        async for m in client.get_chat_members(
            chat_id, filter=ChatMembersFilter.ADMINISTRATORS
        ):
            if not admins_tasks.get(chat_id):
                return await proses.edit_text(
                    "❌ Mention dibatalkan!",
                    parse_mode=ParseMode.HTML,
                )
            mu = _safe_user(m)
            if mu.is_deleted or mu.is_bot:
                continue
            usernum += 1
            total_tagged += 1
            # FIX: Gunakan HTML mention, bukan Markdown
            usertxt += f'<a href="tg://user?id={mu.id}">{random_emoji()}</a> '
            if usernum == 7:
                base = (
                    f"<blockquote expandable>{text}\n\n"
                    f"{usertxt.strip()}</blockquote>\n\n"
                    f"<blockquote>@groupdanbotgratis</blockquote>"
                )
                if replied:
                    await replied.reply_text(
                        base,
                        disable_web_page_preview=True,
                        parse_mode=ParseMode.HTML,
                    )
                else:
                    await client.send_message(
                        chat_id,
                        base,
                        disable_web_page_preview=True,
                        parse_mode=ParseMode.HTML,
                    )
                await asyncio.sleep(2)
                usernum = 0
                usertxt = ""

        if usernum != 0:
            base = (
                f"<blockquote expandable>{text}\n\n"
                f"{usertxt.strip()}</blockquote>\n\n"
                f"<blockquote>@groupdanbotgratis</blockquote>"
            )
            if replied:
                await replied.reply_text(
                    base,
                    disable_web_page_preview=True,
                    parse_mode=ParseMode.HTML,
                )
            else:
                await client.send_message(
                    chat_id,
                    base,
                    disable_web_page_preview=True,
                    parse_mode=ParseMode.HTML,
                )

    except FloodWait as e:
        await asyncio.sleep(e.value)
    finally:
        admins_tasks.pop(chat_id, None)

    # Pesan selesai (auto hapus 1 menit)
    done_msg = await client.send_message(
        chat_id,
        f"✅ <b>Tagall Admin Selesai!</b>\n\n"
        f"👤 <b>Admin:</b> {admin_name}\n"
        f"👥 <b>Total Admin Ditag:</b> {total_tagged}\n\n"
        f"🗑 <i>Pesan ini akan dihapus dalam 10 menit.</i>\n\n"
        f"@groupdanbotgratis",
        parse_mode=ParseMode.HTML,
    )
    await proses.delete()
    await asyncio.sleep(600)  # 10 menit
    try:
        await done_msg.delete()
    except Exception:
        pass


# ───────────────────────────────────────────────────────────────
# COMMAND: /report (non-admin dapat tag admin)
# ───────────────────────────────────────────────────────────────
@Bot.on_message(
    filters.command(["report"], prefixes=["/", "@"])
    & filters.group
)
async def report_cmd(client, message):
    if not message.from_user:
        return
    chat_id = message.chat.id

    # Bot admin check
    if not await is_bot_admin(client, chat_id):
        await message.reply(
            "<blockquote>⚠️ <b>ʙᴏᴛ ʙᴇʟᴜᴍ ᴍᴇɴᴊᴀᴅɪ ᴀᴅᴍɪɴ!</b>\n\nᴊᴀᴅɪᴋᴀɴ ʙᴏᴛ ꜱᴇʙᴀɢᴀɪ ᴀᴅᴍɪɴ ᴅɪ ɢʀᴏᴜᴘ ɪɴɪ "
            "\nᴛᴇʀʟᴇʙɪʜ ᴅᴀʜᴜʟᴜ ꜱᴇʙᴇʟᴜᴍ ᴍᴇɴɢɢᴜɴᴀᴋᴀɴ <code>/report</code></blockquote>",
            parse_mode=ParseMode.HTML)
        return
    from_user_id = message.from_user.id
    admins = [
        _safe_user(admin).id
        async for admin in client.get_chat_members(
            chat_id, filter=ChatMembersFilter.ADMINISTRATORS
        )
    ]
    if from_user_id in admins:
        return await message.reply_text(
            "⚠️ Kamu adalah admin!\nKamu tidak bisa melaporkan user ke admin."
        )

    if len(message.text.split()) <= 1 and not message.reply_to_message:
        return await message.reply_text("Reply ke pesan untuk melaporkan user tersebut.")

    reply = message.reply_to_message or message
    reply_user_id = reply.from_user.id if reply.from_user else reply.sender_chat.id
    linked_chat = (await client.get_chat(chat_id)).linked_chat
    me = await client.get_me()
    bot_id = me.id
    if reply_user_id == bot_id:
        return await message.reply_text("Kenapa aku report diriku sendiri? 🤔")
    if (
        reply_user_id in admins
        or reply_user_id == chat_id
        or (linked_chat and reply_user_id == linked_chat.id)
    ):
        return await message.reply_text("User yang kamu reply adalah admin!")

    user_mention = reply.from_user.mention if reply.from_user else "user tersebut"
    text = f"Reported {user_mention} to admins!"

    for admin in admins:
        admin_member = await client.get_chat_member(chat_id, admin)
        if not admin_member.user.is_bot and not admin_member.user.is_deleted:
            # FIX: Gunakan HTML invisible mention, bukan Markdown
            text += f'<a href="tg://user?id={admin}">\u2063</a>'

    await reply.reply_text(text, parse_mode=ParseMode.HTML)


__MODULE__ = "Tagall"
__HELP__ = """<blockquote><b>✅<u>Tᴀɢᴀʟʟ Cᴏᴍᴍᴀɴᴅs:</u>

/utag | /all | /tagall [teks] - Tag semua member (pilih durasi)
/tagadmins [teks] - Tag semua admin
/report [reply] - Laporkan user ke admin

/cancel - Hentikan tagall yang berjalan

<u>Fɪᴛᴜʀ:</u>
• Pilihan durasi (3/5/10/30/60 menit atau bebas)
• Tombol inline Stop
• Auto-delete pesan setelah 1 menit
• Support reply ke foto/video

<b>Note:</b> Hanya admin yang bisa menggunakan tagall.
</b></blockquote>
"""
