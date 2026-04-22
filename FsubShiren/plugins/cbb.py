from pyrogram import Client
from bot import Bot
from config import (OWNER_ID, ABOUT_TXT, HELP_TXT, START_MSG, START_PIC,
    ANTIGCAST_HELP, TAGALL_HELP, FSUB_HELP, ANTISPAM_HELP,
    BIOCHECK_HELP, NSFW_HELP, COPYRIGHT_HELP, MASSREPORT_HELP)
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery


def help_page_1():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🛡 Anti Gcast", callback_data="help_antigcast"),
         InlineKeyboardButton("📢 Tag All", callback_data="help_tagall")],
        [InlineKeyboardButton("🚫 Anti Spam", callback_data="help_antispam"),
         InlineKeyboardButton("🔗 Force Sub", callback_data="help_fsub")],
        [InlineKeyboardButton("▶️ Next »", callback_data="help_page_2")],
        [InlineKeyboardButton("🏠 Home", callback_data="start"),
         InlineKeyboardButton("❌ Close", callback_data="close")]
    ])


def help_page_2():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔒 Bio Check", callback_data="help_biocheck"),
         InlineKeyboardButton("🔞 NSFW", callback_data="help_nsfw")],
        [InlineKeyboardButton("©️ Copyright", callback_data="help_copyright"),
         InlineKeyboardButton("🚨 Mass Report", callback_data="help_massreport")],
        [InlineKeyboardButton("« Prev ◀️", callback_data="help_page_1")],
        [InlineKeyboardButton("🏠 Home", callback_data="start"),
         InlineKeyboardButton("❌ Close", callback_data="close")]
    ])


def back_btn(page):
    cb = "help_page_1" if page == 1 else "help_page_2"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅️ Kembali", callback_data=cb),
         InlineKeyboardButton("❌ Close", callback_data="close")]
    ])


HELP_TXT_P2 = """<b>📖 Panduan Fitur Bot (2/2)</b>

<blockquote expandable>Halaman kedua berisi fitur proteksi lanjutan. Klik tombol di bawah untuk melihat detail masing-masing fitur! 👇</blockquote>"""


@Bot.on_callback_query()
async def cb_handler(client: Bot, query: CallbackQuery):
    data = query.data

    if data == "help" or data == "help_page_1":
        await query.message.edit_caption(caption=HELP_TXT, reply_markup=help_page_1())
    elif data == "help_page_2":
        await query.message.edit_caption(caption=HELP_TXT_P2, reply_markup=help_page_2())
    elif data == "help_antigcast":
        await query.message.edit_caption(caption=ANTIGCAST_HELP, reply_markup=back_btn(1))
    elif data == "help_tagall":
        await query.message.edit_caption(caption=TAGALL_HELP, reply_markup=back_btn(1))
    elif data == "help_antispam":
        await query.message.edit_caption(caption=ANTISPAM_HELP, reply_markup=back_btn(1))
    elif data == "help_fsub":
        await query.message.edit_caption(caption=FSUB_HELP, reply_markup=back_btn(1))
    elif data == "help_biocheck":
        await query.message.edit_caption(caption=BIOCHECK_HELP, reply_markup=back_btn(2))
    elif data == "help_nsfw":
        await query.message.edit_caption(caption=NSFW_HELP, reply_markup=back_btn(2))
    elif data == "help_copyright":
        await query.message.edit_caption(caption=COPYRIGHT_HELP, reply_markup=back_btn(2))
    elif data == "help_massreport":
        await query.message.edit_caption(caption=MASSREPORT_HELP, reply_markup=back_btn(2))
    elif data == "about":
        await query.message.edit_caption(caption=ABOUT_TXT, reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🏠 Home", callback_data="start"),
             InlineKeyboardButton("❌ Close", callback_data="close")]
        ]))
    elif data == "start":
        await query.message.edit_caption(caption=START_MSG.format(
            first=query.from_user.first_name, last=query.from_user.last_name,
            username=None if not query.from_user.username else '@' + query.from_user.username,
            mention=query.from_user.mention, id=query.from_user.id
        ), reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📌 About", callback_data='about'),
             InlineKeyboardButton("👤 Owner", url='https://t.me/RimZoHun')],
            [InlineKeyboardButton("⚙️ Help Commands", callback_data='help')],
            [InlineKeyboardButton("🔗 Share Bot", url='https://telegram.me/share/url?text=%2A%2ABest%20Adult%20Network%20in%20Telegram%2A%2A%0A%0Ahttps://t.me/ZonaDewasaNew%0A%0A%2A%2AJoin%20Now%2A%2A')]
        ]))
    elif data == "close":
        await query.message.delete()
        try:
            await query.message.reply_to_message.delete()
        except:
            pass
