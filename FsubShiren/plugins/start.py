import os
import asyncio
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from pyrogram.errors import FloodWait, UserIsBlocked, InputUserDeactivated

import os
import sys
from bot import Bot
from config import (
    ADMINS, OWNER_ID, FORCE_MSG_START, FORCE_MSG_LINK, START_MSG,
    CUSTOM_CAPTION, DISABLE_CHANNEL_BUTTON, PROTECT_CONTENT,
    START_PIC, ABOUT_TXT, HELP_TXT, FORCE_PIC_START, FORCE_PIC_LINK,
    FSUB_START_CHANNELS, FSUB_LINK_CHANNELS
)
from helper_func import (
    is_subscribed_start, is_subscribed_link,
    encode, decode, get_messages
)
from database.database import add_user, del_user, full_userbase, present_user, full_groupbase, full_groupbase_details, del_group


async def delete_after_delay(message, delay):
    """v13 FIX: Handle both Message objects and other types safely."""
    await asyncio.sleep(delay)
    try:
        if hasattr(message, 'delete'):
            await message.delete()
        elif hasattr(message, 'id') and hasattr(message, 'chat'):
            # Fallback: try manual delete via client
            pass
    except Exception as e:
        import logging
        logging.debug(f"delete_after_delay failed: {e}")


def build_channel_buttons(invitelinks, channels):
    buttons = []
    row = []
    for idx, channel_id in enumerate(channels):
        if channel_id in invitelinks:
            row.append(InlineKeyboardButton(text=f"📢 ᴄʜᴀɴɴᴇʟ {idx+1}", url=invitelinks[channel_id]))
            if len(row) == 2:
                buttons.append(row)
                row = []
    if row:
        buttons.append(row)
    return buttons


@Bot.on_message(filters.command('start') & filters.private)
async def start_command(client: Client, message: Message):
    user_id = message.from_user.id
    if not await present_user(user_id):
        try:
            await add_user(user_id)
        except:
            pass

    text = message.text
    # Parse deep link parameter
    args = text.split(" ", 1)
    deep_link_param = args[1] if len(args) > 1 else None
    
    # "true" is used by the "Sudah Join?" button, not a file link
    RESERVED_PARAMS = ("true",)
    has_link = deep_link_param is not None and deep_link_param not in RESERVED_PARAMS

    if has_link:
        if not await is_subscribed_link(client, user_id):
            await show_not_joined_link(client, message)
            return

        base64_string = deep_link_param
        string = await decode(base64_string)
        argument = string.split("-")
        if len(argument) == 3:
            try:
                start = int(int(argument[1]) / abs(client.db_channel.id))
                end = int(int(argument[2]) / abs(client.db_channel.id))
            except:
                return
            if start <= end:
                ids = range(start, end+1)
            else:
                ids = []
                i = start
                while True:
                    ids.append(i)
                    i -= 1
                    if i < end:
                        break
        elif len(argument) == 2:
            try:
                ids = [int(int(argument[1]) / abs(client.db_channel.id))]
            except:
                return
        else:
            return

        temp_msg = await message.reply("⏳ ᴛᴜɴɢɢᴜ ꜱᴇʙᴇɴᴛᴀʀ ʏᴀ...")
        try:
            messages = await get_messages(client, ids)
        except Exception as e:
            import logging
            logging.error(f"get_messages failed: {e}")
            await message.reply_text("❌ ᴏᴏᴘꜱ, ᴀᴅᴀ ʏᴀɴɢ ᴇʀʀᴏʀ ɴɪʜ!")
            return
        await temp_msg.delete()

        # v13 FIX: Track how many files were actually sent
        sent_count = 0
        for msg in messages:
            if bool(CUSTOM_CAPTION) & bool(msg.document):
                caption = CUSTOM_CAPTION.format(
                    previouscaption="" if not msg.caption else msg.caption.html,
                    filename=msg.document.file_name
                )
            else:
                caption = "" if not msg.caption else msg.caption.html
            if DISABLE_CHANNEL_BUTTON:
                reply_markup = msg.reply_markup
            else:
                reply_markup = None
            try:
                if msg and (msg.text or msg.photo or msg.document or msg.video or msg.audio or msg.sticker or msg.voice or msg.animation or msg.video_note or msg.contact or msg.location or msg.venue or msg.poll):
                    k = await msg.copy(chat_id=message.from_user.id, caption=caption, parse_mode=ParseMode.HTML, reply_markup=reply_markup, protect_content=PROTECT_CONTENT)
                    sent_count += 1
                    await asyncio.sleep(0.01)
                    if k is not None and hasattr(k, 'delete'):
                        asyncio.create_task(delete_after_delay(k, 1800))
            except FloodWait as e:
                await asyncio.sleep(e.x)
                try:
                    await msg.copy(chat_id=message.from_user.id, caption=caption, parse_mode=ParseMode.HTML, reply_markup=reply_markup, protect_content=PROTECT_CONTENT)
                    sent_count += 1
                except Exception:
                    pass
            except Exception as e:
                import logging
                logging.warning(f"Failed to copy message: {e}")

        # v13 FIX: Show appropriate message based on actual delivery
        if sent_count > 0:
            await message.reply_text("<b>⚠️ ꜰɪʟᴇ ᴀᴋᴀɴ ᴛᴇʀʜᴀᴘᴜꜱ ᴏᴛᴏᴍᴀᴛɪꜱ ᴅᴀʟᴀᴍ 30 ᴍᴇɴɪᴛ!\nꜱᴇɢᴇʀᴀ ꜰᴏʀᴡᴀʀᴅ ᴋᴇ ꜱᴀᴠᴇᴅ ᴍᴇꜱꜱᴀɢᴇꜱ ʏᴀ~ 📩</b>")
        else:
            await message.reply_text("<b>❌ ᴍᴀᴀꜰ, ꜰɪʟᴇ ꜱᴜᴅᴀʜ ᴛɪᴅᴀᴋ ᴛᴇʀꜱᴇᴅɪᴀ ᴀᴛᴀᴜ ᴛᴇʟᴀʜ ᴅɪʜᴀᴘᴜꜱ ᴅᴀʀɪ ᴅᴀᴛᴀʙᴀꜱᴇ.</b>")
        return
    else:
        if not await is_subscribed_start(client, user_id):
            await show_not_joined_start(client, message)
            return

        reply_markup = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("📌 ᴀʙᴏᴜᴛ", callback_data='about'),
                InlineKeyboardButton("🦋 ᴀꜱᴜᴘᴀɴ", url='https://t.me/+iOWb5yQyWaViODZl')
            ],
            [InlineKeyboardButton("⚙️ ʜᴇʟᴘ ᴄᴏᴍᴍᴀɴᴅꜱ", callback_data='help')],
            [InlineKeyboardButton("🔗 ꜱʜᴀʀᴇ ʙᴏᴛ", url='https://telegram.me/share/url?text=%2A%2ABest%20Adult%20Network%20in%20Telegram%2A%2A%0A%0Ahttps://t.me/ZonaDewasaNew%0A%0A%2A%2AJoin%20Now%2A%2A')],
        ])
        await message.reply_photo(photo=START_PIC, caption=START_MSG.format(
            first=message.from_user.first_name, last=message.from_user.last_name,
            username=None if not message.from_user.username else '@' + message.from_user.username,
            mention=message.from_user.mention, id=message.from_user.id
        ), reply_markup=reply_markup)
        return


async def show_not_joined_start(client, message):
    buttons = build_channel_buttons(client.start_invitelinks, FSUB_START_CHANNELS)
    try:
        buttons.append([InlineKeyboardButton(text='✅ ꜱᴜᴅᴀʜ ᴊᴏɪɴ? ᴋʟɪᴋ ᴅɪꜱɪɴɪ!', url=f"https://t.me/{client.username}?start=true")])
    except:
        pass
    await message.reply_photo(photo=FORCE_PIC_START, caption=FORCE_MSG_START.format(
        first=message.from_user.first_name, last=message.from_user.last_name,
        username=None if not message.from_user.username else '@' + message.from_user.username,
        mention=message.from_user.mention, id=message.from_user.id
    ), reply_markup=InlineKeyboardMarkup(buttons))


async def show_not_joined_link(client, message):
    buttons = build_channel_buttons(client.link_invitelinks, FSUB_LINK_CHANNELS)
    try:
        buttons.append([InlineKeyboardButton(text='✅ ꜱᴜᴅᴀʜ ᴊᴏɪɴ? ᴀᴍʙɪʟ ꜰɪʟᴇ!', url=f"https://t.me/{client.username}?start={message.command[1]}")])
    except IndexError:
        pass
    await message.reply_photo(photo=FORCE_PIC_LINK, caption=FORCE_MSG_LINK.format(
        first=message.from_user.first_name, last=message.from_user.last_name,
        username=None if not message.from_user.username else '@' + message.from_user.username,
        mention=message.from_user.mention, id=message.from_user.id
    ), reply_markup=InlineKeyboardMarkup(buttons))


WAIT_MSG = "<b>⏳ ᴛᴜɴɢɢᴜ ꜱᴇʙᴇɴᴛᴀʀ...</b>"

@Bot.on_message(filters.command('users') & filters.private & filters.user(ADMINS))
async def get_users(client: Bot, message: Message):
    msg = await client.send_message(chat_id=message.chat.id, text=WAIT_MSG)
    users = await full_userbase()
    groups = await full_groupbase()
    await msg.edit(f"📊 <b>{len(users)}</b> ᴜꜱᴇʀ & <b>{len(groups)}</b> ɢʀᴏᴜᴘ ᴍᴇɴɢɢᴜɴᴀᴋᴀɴ ʙᴏᴛ ɪɴɪ")

@Bot.on_message(filters.private & filters.command('broadcast') & filters.user(OWNER_ID))
async def send_text(client: Bot, message: Message):
    """Broadcast All - Kirim ke semua USER + GROUP"""
    if message.reply_to_message:
        query_users = await full_userbase()
        query_groups = await full_groupbase()
        broadcast_msg = message.reply_to_message
        total = 0; successful = 0; blocked = 0; deleted = 0; unsuccessful = 0
        group_success = 0; group_fail = 0; group_left = 0
        
        pls_wait = await message.reply("<i>📡 ʙʀᴏᴀᴅᴄᴀꜱᴛɪɴɢ ᴋᴇ ꜱᴇᴍᴜᴀ ᴜꜱᴇʀ & ɢʀᴏᴜᴘ...</i>")
        
        # --- Broadcast ke Users ---
        for chat_id in query_users:
            try:
                await broadcast_msg.copy(chat_id); successful += 1
            except FloodWait as e:
                await asyncio.sleep(e.x); await broadcast_msg.copy(chat_id); successful += 1
            except UserIsBlocked: await del_user(chat_id); blocked += 1
            except InputUserDeactivated: await del_user(chat_id); deleted += 1
            except: unsuccessful += 1
            total += 1
        
        # --- Broadcast ke Groups ---
        for chat_id in query_groups:
            try:
                await broadcast_msg.copy(chat_id); group_success += 1
            except FloodWait as e:
                await asyncio.sleep(e.x); await broadcast_msg.copy(chat_id); group_success += 1
            except Exception as e:
                err_msg = str(e).lower()
                if "kicked" in err_msg or "banned" in err_msg or "not a member" in err_msg or "chat not found" in err_msg:
                    await del_group(chat_id); group_left += 1
                else:
                    group_fail += 1
            total += 1
        
        status = f"""<b>📡 ʙʀᴏᴀᴅᴄᴀꜱᴛ ᴀʟʟ ꜱᴇʟᴇꜱᴀɪ!</b>

<b>👤 ᴜꜱᴇʀ:</b>
  👥 ᴛᴏᴛᴀʟ: <code>{len(query_users)}</code>
  ✅ ʙᴇʀʜᴀꜱɪʟ: <code>{successful}</code>
  🚫 ʙʟᴏᴄᴋᴇᴅ: <code>{blocked}</code>
  💀 ᴀᴋᴜɴ ᴛᴇʀʜᴀᴘᴜꜱ: <code>{deleted}</code>
  ❌ ɢᴀɢᴀʟ: <code>{unsuccessful}</code>

<b>👥 ɢʀᴏᴜᴘ:</b>
  👥 ᴛᴏᴛᴀʟ: <code>{len(query_groups)}</code>
  ✅ ʙᴇʀʜᴀꜱɪʟ: <code>{group_success}</code>
  🚪 ʙᴏᴛ ᴅɪᴋᴇʟᴜᴀʀᴋᴀɴ: <code>{group_left}</code>
  ❌ ɢᴀɢᴀʟ: <code>{group_fail}</code>"""
        return await pls_wait.edit(status)
    else:
        await message.reply("<b>⚠️ ʀᴇᴘʟʏ ᴋᴇ ꜱᴇʙᴜᴀʜ ᴘᴇꜱᴀɴ ᴜɴᴛᴜᴋ ʙʀᴏᴀᴅᴄᴀꜱᴛ!</b>")


@Bot.on_message(filters.private & filters.command('broadcastgroup') & filters.user(OWNER_ID))
async def send_to_groups(client: Bot, message: Message):
    """Broadcast Group - Kirim ke semua GROUP saja"""
    if message.reply_to_message:
        query_groups = await full_groupbase()
        broadcast_msg = message.reply_to_message
        group_success = 0; group_fail = 0; group_left = 0
        
        if not query_groups:
            await message.reply("<b>⚠️ ʙᴇʟᴜᴍ ᴀᴅᴀ ɢʀᴏᴜᴘ ʏᴀɴɢ ᴛᴇʀᴅᴀꜰᴛᴀʀ!</b>\nʙᴏᴛ ᴀᴋᴀɴ ᴏᴛᴏᴍᴀᴛɪꜱ ᴍᴇɴʏɪᴍᴘᴀɴ ɢʀᴏᴜᴘ ꜱᴀᴀᴛ ᴀᴅᴀ ᴀᴋᴛɪᴠɪᴛᴀꜱ.")
            return
        
        pls_wait = await message.reply(f"<i>📡 ʙʀᴏᴀᴅᴄᴀꜱᴛɪɴɢ ᴋᴇ {len(query_groups)} ɢʀᴏᴜᴘ...</i>")
        
        for chat_id in query_groups:
            try:
                await broadcast_msg.copy(chat_id); group_success += 1
            except FloodWait as e:
                await asyncio.sleep(e.x); await broadcast_msg.copy(chat_id); group_success += 1
            except Exception as e:
                err_msg = str(e).lower()
                if "kicked" in err_msg or "banned" in err_msg or "not a member" in err_msg or "chat not found" in err_msg:
                    await del_group(chat_id); group_left += 1
                else:
                    group_fail += 1
        
        status = f"""<b>📡 ʙʀᴏᴀᴅᴄᴀꜱᴛ ɢʀᴏᴜᴘ ꜱᴇʟᴇꜱᴀɪ!</b>

👥 ᴛᴏᴛᴀʟ ɢʀᴏᴜᴘ: <code>{len(query_groups)}</code>
✅ ʙᴇʀʜᴀꜱɪʟ: <code>{group_success}</code>
🚪 ʙᴏᴛ ᴅɪᴋᴇʟᴜᴀʀᴋᴀɴ: <code>{group_left}</code>
❌ ɢᴀɢᴀʟ: <code>{group_fail}</code>"""
        return await pls_wait.edit(status)
    else:
        await message.reply("<b>⚠️ ʀᴇᴘʟʏ ᴋᴇ ꜱᴇʙᴜᴀʜ ᴘᴇꜱᴀɴ ᴜɴᴛᴜᴋ ʙʀᴏᴀᴅᴄᴀꜱᴛ!</b>")


@Bot.on_message(filters.private & filters.command('broadcastuser') & filters.user(OWNER_ID))
async def send_to_users(client: Bot, message: Message):
    """Broadcast User Only - Kirim ke semua USER saja (command lama)"""
    if message.reply_to_message:
        query = await full_userbase()
        broadcast_msg = message.reply_to_message
        total = 0; successful = 0; blocked = 0; deleted = 0; unsuccessful = 0
        pls_wait = await message.reply("<i>📡 ʙʀᴏᴀᴅᴄᴀꜱᴛɪɴɢ ᴋᴇ ꜱᴇᴍᴜᴀ ᴜꜱᴇʀ...</i>")
        for chat_id in query:
            try:
                await broadcast_msg.copy(chat_id); successful += 1
            except FloodWait as e:
                await asyncio.sleep(e.x); await broadcast_msg.copy(chat_id); successful += 1
            except UserIsBlocked: await del_user(chat_id); blocked += 1
            except InputUserDeactivated: await del_user(chat_id); deleted += 1
            except: unsuccessful += 1
            total += 1
        status = f"""<b>📡 ʙʀᴏᴀᴅᴄᴀꜱᴛ ᴜꜱᴇʀ ꜱᴇʟᴇꜱᴀɪ!</b>

👥 ᴛᴏᴛᴀʟ: <code>{total}</code>
✅ ʙᴇʀʜᴀꜱɪʟ: <code>{successful}</code>
🚫 ʙʟᴏᴄᴋᴇᴅ: <code>{blocked}</code>
💀 ᴀᴋᴜɴ ᴛᴇʀʜᴀᴘᴜꜱ: <code>{deleted}</code>
❌ ɢᴀɢᴀʟ: <code>{unsuccessful}</code>"""
        return await pls_wait.edit(status)
    else:
        await message.reply("<b>⚠️ ʀᴇᴘʟʏ ᴋᴇ ꜱᴇʙᴜᴀʜ ᴘᴇꜱᴀɴ ᴜɴᴛᴜᴋ ʙʀᴏᴀᴅᴄᴀꜱᴛ!</b>")


@Bot.on_message(filters.private & filters.command('groups') & filters.user(OWNER_ID))
async def get_groups(client: Bot, message: Message):
    """Lihat jumlah group yang terdaftar"""
    groups = await full_groupbase()
    await message.reply(f"📊 <b>{len(groups)}</b> ɢʀᴏᴜᴘ ᴛᴇʀᴅᴀꜰᴛᴀʀ ᴅɪ ʙᴏᴛ ɪɴɪ")

@Bot.on_message(filters.private & filters.command('restart') & filters.user(OWNER_ID))
async def restart_bot(client: Bot, message: Message):
    """Restart bot - Owner only"""
    await message.reply("<b>🔄 ʙᴏᴛ ꜱᴇᴅᴀɴɢ ᴅɪ-ʀᴇꜱᴛᴀʀᴛ...</b>")
    async def _restart():
        await asyncio.sleep(1)
        os.execl(sys.executable, sys.executable, *sys.argv)
    asyncio.create_task(_restart())


@Bot.on_message(filters.private & filters.command(['shutdown', 'off']) & filters.user(OWNER_ID))
async def shutdown_bot(client: Bot, message: Message):
    """Shutdown bot - Owner only"""
    await message.reply("<b>⛔ ʙᴏᴛ ᴅɪᴍᴀᴛɪᴋᴀɴ. ꜱᴀᴍᴘᴀɪ ᴊᴜᴍᴘᴀ~</b>")
    async def _shutdown():
        await asyncio.sleep(1)
        os._exit(0)
    asyncio.create_task(_shutdown())


@Bot.on_message(filters.private & filters.command('listgroup') & filters.user(OWNER_ID))
async def list_groups(client: Bot, message: Message):
    """List semua group bot - Owner only"""
    msg = await client.send_message(chat_id=message.chat.id, text=WAIT_MSG)
    groups = await full_groupbase_details()
    
    if not groups:
        await msg.edit("<b>\u26a0\ufe0f \u0299\u1d07\u029f\u1d1c\u1d0d \u1d00\u1d05\u1d00 \u0262\u0280\u1d0f\u1d1c\u1d18 \u1d1b\u1d07\u0280\u1d05\u1d00\ua730\u1d1b\u1d00\u0280!</b>\n\u0262\u0280\u1d0f\u1d1c\u1d18 \u1d00\u1d0b\u1d00\u0274 \u1d0f\u1d1b\u1d0f\u1d0d\u1d00\u1d1b\u026a\ua730 \u1d1b\u1d07\u0280\u1d05\u1d00\ua730\u1d1b\u1d00\u0280 \ua730\u1d00\u1d00\u1d1b \u1d00\u1d05\u1d00 \u1d00\u1d0b\u1d1b\u026a\u1d20\u026a\u1d1b\u1d00\ua730.")
        return
    
    text = f"<b>\ud83d\udcca \u1d05\u1d00\ua730\u1d1b\u1d00\u0280 \u0262\u0280\u1d0f\u1d1c\u1d18 ({len(groups)}):</b>\n\n"
    
    for i, g in enumerate(groups, 1):
        gid = g['id']
        title = g['title'] or 'Unknown'
        text += f"{i}. <b>{title}</b>\n   <code>{gid}</code>\n\n"
        
        # Telegram message limit ~4096 chars, split if needed
        if len(text) > 3500 and i < len(groups):
            text += f"<i>...dan {len(groups) - i} group lainnya</i>"
            break
    
    await msg.edit(text)


@Bot.on_message(filters.private & filters.command('broadcastpin') & filters.user(OWNER_ID))
async def send_and_pin(client: Bot, message: Message):
    """Broadcast + Pin - Kirim dan PIN pesan ke semua USER (private chat)"""
    if message.reply_to_message:
        query = await full_userbase()
        broadcast_msg = message.reply_to_message
        total = 0; successful = 0; pinned = 0; blocked = 0; deleted = 0; unsuccessful = 0; pin_fail = 0
        pls_wait = await message.reply("<i>\ud83d\udccc \u0299\u0280\u1d0f\u1d00\u1d05\u1d04\u1d00\u028d\u1d1b\u026a\u0274\u0262 + \u1d18\u026a\u0274 \u1d0b\u1d07 \ua731\u1d07\u1d0d\u1d1c\u1d00 \u1d1c\ua731\u1d07\u0280...</i>")
        for chat_id in query:
            try:
                sent = await broadcast_msg.copy(chat_id)
                successful += 1
                # Pin the sent message
                try:
                    await client.pin_chat_message(
                        chat_id=chat_id,
                        message_id=sent.id,
                        disable_notification=True,
                        both_sides=True
                    )
                    pinned += 1
                except Exception as pin_err:
                    pin_fail += 1
            except FloodWait as e:
                await asyncio.sleep(e.x)
                try:
                    sent = await broadcast_msg.copy(chat_id)
                    successful += 1
                    try:
                        await client.pin_chat_message(
                            chat_id=chat_id,
                            message_id=sent.id,
                            disable_notification=True,
                            both_sides=True
                        )
                        pinned += 1
                    except:
                        pin_fail += 1
                except:
                    unsuccessful += 1
            except UserIsBlocked:
                await del_user(chat_id); blocked += 1
            except InputUserDeactivated:
                await del_user(chat_id); deleted += 1
            except:
                unsuccessful += 1
            total += 1
        status = f"""<b>\ud83d\udccc \u0299\u0280\u1d0f\u1d00\u1d05\u1d04\u1d00\ua731\u1d1b + \u1d18\u026a\u0274 \ua731\u1d07\u029f\u1d07\ua731\u1d00\u026a!</b>

\ud83d\udc65 \u1d1b\u1d0f\u1d1b\u1d00\u029f: <code>{total}</code>
\u2705 \u0299\u1d07\u0280\u029c\u1d00\ua731\u026a\u029f \u1d0b\u026a\u0280\u026a\u1d0d: <code>{successful}</code>
\ud83d\udccc \u0299\u1d07\u0280\u029c\u1d00\ua731\u026a\u029f \u1d18\u026a\u0274: <code>{pinned}</code>
\ud83d\udccc \u0262\u1d00\u0262\u1d00\u029f \u1d18\u026a\u0274: <code>{pin_fail}</code>
\ud83d\udeab \u0299\u029f\u1d0f\u1d04\u1d0b\u1d07\u1d05: <code>{blocked}</code>
\ud83d\udc80 \u1d00\u1d0b\u1d1c\u0274 \u1d1b\u1d07\u0280\u029c\u1d00\u1d18\u1d1c\ua731: <code>{deleted}</code>
\u274c \u0262\u1d00\u0262\u1d00\u029f: <code>{unsuccessful}</code>"""
        return await pls_wait.edit(status)
    else:
        await message.reply("<b>\u26a0\ufe0f \u0280\u1d07\u1d18\u029f\u028f \u1d0b\u1d07 \ua731\u1d07\u0299\u1d1c\u1d00\u029c \u1d18\u1d07\ua731\u1d00\u0274 \u1d1c\u0274\u1d1b\u1d1c\u1d0b \u0299\u0280\u1d0f\u1d00\u1d05\u1d04\u1d00\ua731\u1d1b + \u1d18\u026a\u0274!</b>")
