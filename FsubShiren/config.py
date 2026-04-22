#(©)CodeXBotz
#Recoded By @RimZohun

import os, logging
from logging.handlers import RotatingFileHandler

TG_BOT_TOKEN = os.environ.get("TG_BOT_TOKEN", "8280724333:AAEHzTJY9jndqFKfDO7lqm75nWxylaUTdnE")

#Your API ID from my.telegram.org
APP_ID = int(os.environ.get("APP_ID", "35394792"))

#Your API Hash from my.telegram.org
API_HASH = os.environ.get("API_HASH", "c94e28d851da859a7bd20a0280f45032")

#Your db channel Id
CHANNEL_ID = int(os.environ.get("CHANNEL_ID", "-1003731832825"))

#OWNER ID
OWNER_IDS = [1250829780, 1677508415]
OWNER_ID = OWNER_IDS[0]

#Port
PORT = os.environ.get("PORT", "8080")

#Database
DB_URI = os.environ.get("DATABASE_URL", "mongodb+srv://zohunchat:zohunchat@zohunchatbot.cqrejxy.mongodb.net/?appName=zohunchatbot")
DB_NAME = os.environ.get("DATABASE_NAME", "ZohunUbot")
# ============================================================
# DUPLICATE DETECTION SETTINGS (NEW - Cross-Group Detection)
# ============================================================
DUP_THRESHOLD = int(os.environ.get("DUP_THRESHOLD", "2"))       # Min jumlah group berbeda
DUP_TIME_WINDOW = int(os.environ.get("DUP_TIME_WINDOW", "300")) # Detik (5 menit default)
DUP_MIN_LENGTH = int(os.environ.get("DUP_MIN_LENGTH", "20"))    # Min panjang karakter pesan


# ============================================================
# FORCE SUB SETTINGS (Masing-masing max 6, set 0 untuk disable)
# ============================================================

# FSUB START - Untuk user yang pertama kali /start (tanpa link)
FSUB_START_1 = int(os.environ.get("FSUB_START_1", "-1001693596900"))
FSUB_START_2 = int(os.environ.get("FSUB_START_2", "-1003846156104"))
FSUB_START_3 = int(os.environ.get("FSUB_START_3", "0"))
FSUB_START_4 = int(os.environ.get("FSUB_START_4", "0"))
FSUB_START_5 = int(os.environ.get("FSUB_START_5", "0"))
FSUB_START_6 = int(os.environ.get("FSUB_START_6", "0"))

# FSUB LINK - Untuk user yang mengakses link dari bot
FSUB_LINK_1 = int(os.environ.get("FSUB_LINK_1", "-1003843350981"))
FSUB_LINK_2 = int(os.environ.get("FSUB_LINK_2", "-1003846156104"))
FSUB_LINK_3 = int(os.environ.get("FSUB_LINK_3", "0"))
FSUB_LINK_4 = int(os.environ.get("FSUB_LINK_4", "0"))
FSUB_LINK_5 = int(os.environ.get("FSUB_LINK_5", "0"))
FSUB_LINK_6 = int(os.environ.get("FSUB_LINK_6", "0"))

# Auto-build active channel lists
FSUB_START_CHANNELS = [ch for ch in [
    FSUB_START_1, FSUB_START_2, FSUB_START_3,
    FSUB_START_4, FSUB_START_5, FSUB_START_6
] if ch != 0]

FSUB_LINK_CHANNELS = [ch for ch in [
    FSUB_LINK_1, FSUB_LINK_2, FSUB_LINK_3,
    FSUB_LINK_4, FSUB_LINK_5, FSUB_LINK_6
] if ch != 0]
# ============================================================

TG_BOT_WORKERS = int(os.environ.get("TG_BOT_WORKERS", "4"))

START_PIC = os.environ.get("START_PIC", "https://files.catbox.moe/xdhe2e.jpg")
FORCE_PIC = os.environ.get("FORCE_PIC", "https://files.catbox.moe/xdhe2e.jpg")

FORCE_PIC_START = os.environ.get("FORCE_PIC_START", FORCE_PIC)
FORCE_PIC_LINK = os.environ.get("FORCE_PIC_LINK", FORCE_PIC)

# === MESSAGES WITH EXPANDABLE BLOCKQUOTE ===
START_MSG = os.environ.get("START_MESSAGE", """<b>👋 ʜᴇʏ {mention}! ᴡᴇʟᴄᴏᴍᴇ~</b>
<blockquote expandable>🎉 ꜱᴇɴᴀɴɢ ʙɪꜱᴀ ᴋᴇᴛᴇᴍᴜ ᴋᴀᴍᴜ ᴅɪꜱɪɴɪ!
ᴀᴋᴜ ᴀᴅᴀʟᴀʜ ʙᴏᴛ ᴍᴜʟᴛɪꜰᴜɴɢꜱɪ ᴅᴇɴɢᴀɴ ᴋᴇɢᴜɴᴀᴀɴ ᴜᴛᴀᴍᴀ ᴜɴᴛᴜᴋ ᴀɴᴛɪ ɢᴄᴀꜱᴛ ᴅᴀɴ ꜰɪʟᴇ ꜱʜᴀʀɪɴɢ (ꜰꜱᴜʙ).
ɢᴜɴᴀᴋᴀɴ ʙᴏᴛ ɪɴɪ ꜱᴇᴄᴀʀᴀ ɢʀᴀᴛɪꜱ ᴅᴀɴ ʟɪʜᴀᴛ ꜱᴇᴍᴜᴀ ꜰɪᴛᴜʀ ʏɢ ᴀᴅᴀ ᴅɪ ᴍᴇɴᴜ ʜᴇʟᴘ ᴄᴏᴍᴍᴀɴᴅꜱ.
ꜱᴇᴍᴏɢᴀ ʙᴏᴛ ɪɴɪ ʙɪꜱᴀ ᴍᴇᴍʙᴀɴᴛᴜ ᴋᴇʙᴜᴛᴜʜᴀɴ ᴋᴀʟɪᴀɴ.</blockquote>
ᴋʟɪᴋ ᴛᴏᴍʙᴏʟ ᴅɪ ʙᴀᴡᴀʜ ᴜɴᴛᴜᴋ ᴍᴜʟᴀɪ ᴇxᴘʟᴏʀᴇ ꜰɪᴛᴜʀ-ꜰɪᴛᴜʀ ʏᴀɴɢ ᴛᴇʀꜱᴇᴅɪᴀ! 👇""")

HELP_TXT = """<b>📖 ᴘᴀɴᴅᴜᴀɴ ꜰɪᴛᴜʀ ʙᴏᴛ</b>

<blockquote expandable>ʙᴇʀɪᴋᴜᴛ ᴀᴅᴀʟᴀʜ ᴅᴀꜰᴛᴀʀ ꜰɪᴛᴜʀ ʏᴀɴɢ ᴛᴇʀꜱᴇᴅɪᴀ ᴅɪ ʙᴏᴛ ɪɴɪ. ꜱᴇᴛɪᴀᴘ ꜰɪᴛᴜʀ ᴅɪʀᴀɴᴄᴀɴɢ ᴜɴᴛᴜᴋ ᴍᴇᴍʙᴀɴᴛᴜ ᴍᴇɴɢᴇʟᴏʟᴀ ɢʀᴏᴜᴘ ᴅᴀɴ ᴍᴇɴʏᴇᴅɪᴀᴋᴀɴ ᴋᴏɴᴛᴇɴ ᴅᴇɴɢᴀɴ ᴀᴍᴀɴ.

ᴋʟɪᴋ ᴛᴏᴍʙᴏʟ ᴅɪ ʙᴀᴡᴀʜ ᴜɴᴛᴜᴋ ᴍᴇʟɪʜᴀᴛ ᴅᴇᴛᴀɪʟ ᴍᴀꜱɪɴɢ-ᴍᴀꜱɪɴɢ ꜰɪᴛᴜʀ! 👇</blockquote>"""

ABOUT_TXT = """<b>📌 ᴛᴇɴᴛᴀɴɢ ʙᴏᴛ</b>

<blockquote expandable>ʙᴏᴛ ɪɴɪ ᴅɪʙᴜᴀᴛ ᴅᴇɴɢᴀɴ ᴘᴇɴᴜʜ ᴅᴇᴅɪᴋᴀꜱɪ ᴜɴᴛᴜᴋ ᴋᴏᴍᴜɴɪᴛᴀꜱ. ᴅɪʟᴇɴɢᴋᴀᴘɪ ᴅᴇɴɢᴀɴ ʙᴇʀʙᴀɢᴀɪ ꜰɪᴛᴜʀ ꜱᴇᴘᴇʀᴛɪ ꜰᴏʀᴄᴇ ꜱᴜʙꜱᴄʀɪʙᴇ, ᴀɴᴛɪ ɢᴄᴀꜱᴛ, ᴀɴᴛɪ ꜱᴘᴀᴍ, ᴛᴀɢ ᴀʟʟ, ᴅᴀɴ ʙᴀɴʏᴀᴋ ʟᴀɢɪ.

• 👤 ᴅᴇᴠᴇʟᴏᴘᴇʀ: <a href=https://t.me/bytzqw>ᴏᴡɴᴇʀ ꜱʜɪʀᴇɴ</a>
• 📢 ᴄʜᴀɴɴᴇʟ: <a href=https://t.me/TOPSHIREN>ꜱʜɪʀᴇɴ</a>
• 💎 ʙᴇꜱᴛ ꜰʀɪᴇɴᴅ: <a href=tg://settings>ᴋᴀᴍᴜ!</a></blockquote>"""

FORCE_MSG_START = os.environ.get("FORCE_MSG_START", """<blockquote><b>🔐 ʜᴇʏ {first}!</b>

ꜱᴇʙᴇʟᴜᴍ ʟᴀɴᴊᴜᴛ ᴍᴇɴɢɢᴜɴᴀᴋᴀɴ ʙᴏᴛ ɪɴɪ, ᴋᴀᴍᴜ ᴘᴇʀʟᴜ ᴊᴏɪɴ ᴋᴇ ᴄʜᴀɴɴᴇʟ ᴋᴀᴍɪ ᴛᴇʀʟᴇʙɪʜ ᴅᴀʜᴜʟᴜ. ᴋʟɪᴋ ᴛᴏᴍʙᴏʟ ᴅɪ ʙᴀᴡᴀʜ ᴜɴᴛᴜᴋ ᴊᴏɪɴ, ʟᴀʟᴜ ʙᴀʟɪᴋ ʟᴀɢɪ ᴋᴇꜱɪɴɪ~ ✨</blockquote>""")

FORCE_MSG_LINK = os.environ.get("FORCE_MSG_LINK", """<b>🔐 ʜᴇʏ {first}!</b>

<blockquote>ᴜɴᴛᴜᴋ ᴍᴇɴɢᴀᴋꜱᴇꜱ ꜰɪʟᴇ ɪɴɪ, ᴋᴀᴍᴜ ᴘᴇʀʟᴜ ᴊᴏɪɴ ᴋᴇ ᴄʜᴀɴɴᴇʟ ᴅɪ ʙᴀᴡᴀʜ ᴛᴇʀʟᴇʙɪʜ ᴅᴀʜᴜʟᴜ. ꜱᴇᴛᴇʟᴀʜ ᴊᴏɪɴ ꜱᴇᴍᴜᴀ ᴄʜᴀɴɴᴇʟ, ᴋʟɪᴋ ᴛᴏᴍʙᴏʟ ᴘᴀʟɪɴɢ ʙᴀᴡᴀʜ ᴜɴᴛᴜᴋ ᴍᴇɴɢᴀᴍʙɪʟ ꜰɪʟᴇ ᴋᴀᴍᴜ~ 📥</blockquote>""")

FORCE_MSG = os.environ.get("FORCE_SUB_MESSAGE", FORCE_MSG_START)
CUSTOM_CAPTION = os.environ.get("CUSTOM_CAPTION", None)
PROTECT_CONTENT = True if os.environ.get('PROTECT_CONTENT', "True") == "True" else False
DISABLE_CHANNEL_BUTTON = os.environ.get("DISABLE_CHANNEL_BUTTON", None) == 'False'
BOT_STATS_TEXT = "<b>📊 ʙᴏᴛ ᴜᴘᴛɪᴍᴇ</b>\n{uptime}"
USER_REPLY_TEXT = "<blockquote>💬 ʜᴇʏ! ᴀᴋᴜ ᴄᴜᴍᴀ ʙɪꜱᴀ ᴅɪᴘᴀᴋᴀɪ ʟᴇᴡᴀᴛ ʟɪɴᴋ ᴀᴛᴀᴜ ᴄᴏᴍᴍᴀɴᴅ ʏᴀ~ ʜᴜʙᴜɴɢɪ <a href=https://t.me/bytzqw>ᴏᴡɴᴇʀ</a> ᴋᴀʟᴀᴜ ʙᴜᴛᴜʜ ʙᴀɴᴛᴜᴀɴ!</blockquote>"

# === HELP TEXTS (expandable blockquote) ===
ANTIGCAST_HELP = """<b>🛡️ ᴀɴᴛɪ ɢᴄᴀꜱᴛ</b>

<blockquote expandable>ꜰɪᴛᴜʀ ᴜɴᴛᴜᴋ ᴍᴇʟɪɴᴅᴜɴɢɪ ɢʀᴏᴜᴘ ᴅᴀʀɪ ᴘᴇꜱᴀɴ ʙʀᴏᴀᴅᴄᴀꜱᴛ ᴍᴀꜱꜱᴀʟ, ꜱᴘᴀᴍ ꜰᴏʀᴡᴀʀᴅ, ᴋᴀᴛᴀ ᴛᴇʀʟᴀʀᴀɴɢ, ᴅᴀɴ ᴘᴇꜱᴀɴ ᴅᴜᴘʟɪᴋᴀᴛ ᴄʀᴏꜱꜱ-ɢʀᴏᴜᴘ.

📋 <b>ᴄᴏᴍᴍᴀɴᴅ ɢʀᴏᴜᴘ (ᴀᴅᴍɪɴ):</b>
• <code>/ankes on/off</code> — ᴏɴ/ᴏꜰꜰ ᴀɴᴛɪ ɢᴄᴀꜱᴛ
• <code>/addankes kata1, kata2</code> — ᴛᴀᴍʙᴀʜ ᴋᴀᴛᴀ
• <code>/addankes</code> (ʀᴇᴘʟʏ) — ᴛᴀᴍʙᴀʜ ᴅᴀʀɪ ʀᴇᴘʟʏ
• <code>/delankes kata</code> — ʜᴀᴘᴜꜱ ᴋᴀᴛᴀ
• <code>/listankes</code> — ʟɪʜᴀᴛ ꜱᴇᴍᴜᴀ ʙʟᴀᴄᴋʟɪꜱᴛ

🔍 <b>ᴅᴜᴘʟɪᴋᴀᴛ ᴅᴇᴛᴇᴋꜱɪ (ᴀᴅᴍɪɴ):</b>
• <code>/ankesthreshold 2</code> — ꜱᴇᴛ ᴍɪɴ ɢʀᴏᴜᴘ (2-10)
• <code>/ankeswindow 300</code> — ꜱᴇᴛ ᴛɪᴍᴇ ᴡɪɴᴅᴏᴡ (60-600 ᴅᴇᴛɪᴋ)
• <code>/ankesminlen 20</code> — ꜱᴇᴛ ᴍɪɴ ᴋᴀʀᴀᴋᴛᴇʀ (10-100)

🌐 <b>ᴄᴏᴍᴍᴀɴᴅ ɢʟᴏʙᴀʟ (ᴏᴡɴᴇʀ):</b>
• <code>/addglobal kata1, kata2</code> — ᴛᴀᴍʙᴀʜ ɢʟᴏʙᴀʟ
• <code>/delglobal kata</code> — ʜᴀᴘᴜꜱ ɢʟᴏʙᴀʟ
• <code>/listglobal</code> — ʟɪʜᴀᴛ ɢʟᴏʙᴀʟ ʙʟᴀᴄᴋʟɪꜱᴛ
• <code>/dupstats</code> — ꜱᴛᴀᴛɪꜱᴛɪᴋ ᴅᴜᴘʟɪᴋᴀᴛ</blockquote>"""



DUPDETECT_HELP = """<b>\U0001f50d \u1d05\u1d1c\u1d18\u029f\u026a\u1d0b\u1d00\u1d1b \u1d05\u1d07\u1d1b\u1d07\u1d0b\ua731\u026a</b>

<blockquote expandable>\ua730\u026a\u1d1b\u1d1c\u0280 \u0299\u1d00\u0280\u1d1c \u1d1c\u0274\u1d1b\u1d1c\u1d0b \u1d0d\u1d07\u0274\u1d05\u1d07\u1d1b\u1d07\u1d0b\ua731\u026a \u1d18\u1d07\ua731\u1d00\u0274 \u1d05\u1d1c\u1d18\u029f\u026a\u1d0b\u1d00\u1d1b (\u1d04\u1d0f\u1d18\u028f-\u1d18\u1d00\ua731\u1d1b\u1d07) \u028f\u1d00\u0274\u0262 \u1d05\u026a\u1d0b\u026a\u0280\u026a\u1d0d \u1d0b\u1d07 \u0299\u1d07\u0299\u1d07\u0280\u1d00\u1d18\u1d00 \u0262\u0280\u1d0f\u1d1c\u1d18 \ua731\u1d07\u1d0b\u1d00\u029f\u026a\u0262\u1d1c\ua731.
\u1d0d\u1d07\u0274\u0262\u0262\u1d1c\u0274\u1d00\u1d0b\u1d00\u0274 \ua731\u026a\ua731\u1d1b\u1d07\u1d0d hash \u1d1c\u0274\u1d1b\u1d1c\u1d0b \u1d0d\u1d07\u1d0d\u0299\u1d00\u0274\u1d05\u026a\u0274\u0262\u1d0b\u1d00\u0274 \u1d18\u1d07\ua731\u1d00\u0274 \u1d00\u0274\u1d1b\u1d00\u0280 \u0262\u0280\u1d0f\u1d1c\u1d18.

\U0001f4cb <b>\u1d04\u1d0f\u1d0d\u1d0d\u1d00\u0274\u1d05 (\u1d00\u1d05\u1d0d\u026a\u0274):</b>
\u2022 <code>/ankesdup on/off</code> \u2014 \u1d0f\u0274/\u1d0f\ua730\ua730 \u1d05\u1d1c\u1d18\u029f\u026a\u1d0b\u1d00\u1d1b \u1d05\u1d07\u1d1b\u1d07\u1d0b\ua731\u026a
\u2022 <code>/ankesthreshold 2</code> \u2014 \u1d0d\u026a\u0274 \u0262\u0280\u1d0f\u1d1c\u1d18 \u0299\u1d07\u0280\u0299\u1d07\u1d05\u1d00
\u2022 <code>/ankeswindow 300</code> \u2014 \u1d21\u1d00\u1d0b\u1d1b\u1d1c \u1d04\u1d07\u1d0b (\u1d05\u1d07\u1d1b\u026a\u1d0b)
\u2022 <code>/ankesminlen 20</code> \u2014 \u1d0d\u026a\u0274 \u1d0b\u1d00\u0280\u1d00\u1d0b\u1d1b\u1d07\u0280

\U0001f310 <b>\u1d04\u1d0f\u1d0d\u1d0d\u1d00\u0274\u1d05 \u1d0f\u1d21\u0274\u1d07\u0280:</b>
\u2022 <code>/dupstats</code> \u2014 \ua731\u1d1b\u1d00\u1d1b\u026a\ua731\u1d1b\u026a\u1d0b \u1d05\u1d1c\u1d18\u029f\u026a\u1d0b\u1d00\u1d1b</blockquote>"""
TAGALL_HELP = """<b>📢 ᴛᴀɢ ᴀʟʟ</b>

<blockquote expandable>ꜰɪᴛᴜʀ ᴜɴᴛᴜᴋ ᴍᴇɴᴛɪᴏɴ ꜱᴇᴍᴜᴀ ᴀɴɢɢᴏᴛᴀ ɢʀᴏᴜᴘ ꜱᴇᴋᴀʟɪɢᴜꜱ.
ᴅɪʟᴇɴɢᴋᴀᴘɪ ᴅᴇɴɢᴀɴ ᴘɪʟɪʜᴀɴ ᴅᴜʀᴀꜱɪ, ᴛᴏᴍʙᴏʟ ꜱᴛᴏᴘ ɪɴʟɪɴᴇ, ᴅᴀɴ ᴀᴜᴛᴏ-ᴅᴇʟᴇᴛᴇ.

📋 ᴅᴀꜰᴛᴀʀ ᴄᴏᴍᴍᴀɴᴅ:
• <code>/utag</code> | <code>/all</code> | <code>/tagall</code> [ᴛᴇᴋꜱ] — ᴛᴀɢ ꜱᴇᴍᴜᴀ ᴍᴇᴍʙᴇʀ (ᴘɪʟɪʜ ᴅᴜʀᴀꜱɪ)
• <code>/tagadmins</code> [ᴛᴇᴋꜱ] — ᴛᴀɢ ꜱᴇᴍᴜᴀ ᴀᴅᴍɪɴ
• <code>/report</code> [ʀᴇᴘʟʏ] — ʟᴀᴘᴏʀᴋᴀɴ ᴜꜱᴇʀ ᴋᴇ ᴀᴅᴍɪɴ
• <code>/cancel</code> | <code>/stoptag</code> — ʜᴇɴᴛɪᴋᴀɴ ᴛᴀɢᴀʟʟ

ꜰɪᴛᴜʀ: ᴅᴜʀᴀꜱɪ (3/5/10/30/60ᴍ/♾️), ɪɴʟɪɴᴇ ꜱᴛᴏᴘ, ᴀᴜᴛᴏ-ᴅᴇʟᴇᴛᴇ, ꜱᴜᴘᴘᴏʀᴛ ᴍᴇᴅɪᴀ</blockquote>"""

ANTISPAM_HELP = """<b>🚫 ᴀɴᴛɪ ꜱᴘᴀᴍ (ᴜʀʟ)</b>

<blockquote expandable>ꜰɪᴛᴜʀ ᴜɴᴛᴜᴋ ᴍᴇɴɢʜᴀᴘᴜꜱ ᴏᴛᴏᴍᴀᴛɪꜱ ꜱᴇᴍᴜᴀ ᴘᴇꜱᴀɴ ʏᴀɴɢ ᴍᴇɴɢᴀɴᴅᴜɴɢ ᴜʀʟ/ʟɪɴᴋ ᴅɪ ɢʀᴏᴜᴘ.
ꜱᴀɴɢᴀᴛ ʙᴇʀɢᴜɴᴀ ᴜɴᴛᴜᴋ ᴍᴇɴᴄᴇɢᴀʜ ꜱᴘᴀᴍ ᴘʀᴏᴍᴏꜱɪ ᴅᴀɴ ᴘʜɪꜱʜɪɴɢ ʟɪɴᴋ.
ᴀᴅᴍɪɴ ɢʀᴏᴜᴘ ᴅɪᴋᴇᴄᴜᴀʟɪᴋᴀɴ ᴅᴀɴ ᴅᴀᴘᴀᴛ ᴍᴇɴɢɪʀɪᴍ ᴜʀʟ ꜱᴇᴄᴀʀᴀ ʙᴇʙᴀꜱ.

📋 ᴅᴀꜰᴛᴀʀ ᴄᴏᴍᴍᴀɴᴅ:
• <code>/antispam on</code> — ᴀᴋᴛɪꜰᴋᴀɴ ᴀɴᴛɪ ꜱᴘᴀᴍ
• <code>/antispam off</code> — ɴᴏɴᴀᴋᴛɪꜰᴋᴀɴ ᴀɴᴛɪ ꜱᴘᴀᴍ</blockquote>"""

FSUB_HELP = """<b>🔗 ꜰᴏʀᴄᴇ ꜱᴜʙꜱᴄʀɪʙᴇ</b>

<blockquote expandable>ʙᴏᴛ ɪɴɪ ᴍᴇɴɢɢᴜɴᴀᴋᴀɴ ꜱɪꜱᴛᴇᴍ ꜰᴏʀᴄᴇ ꜱᴜʙꜱᴄʀɪʙᴇ ᴅᴇɴɢᴀɴ 2 ᴍᴏᴅᴇ ᴛᴇʀᴘɪꜱᴀʜ. 
ꜰꜱᴜʙ ꜱᴛᴀʀᴛ ᴍᴇᴡᴀᴊɪʙᴋᴀɴ ᴜꜱᴇʀ ᴊᴏɪɴ ᴄʜᴀɴɴᴇʟ ꜱᴇʙᴇʟᴜᴍ ᴍᴇɴɢɢᴜɴᴀᴋᴀɴ ʙᴏᴛ, ꜱᴇᴅᴀɴɢᴋᴀɴ ꜰꜱᴜʙ ʟɪɴᴋ ᴍᴇᴡᴀᴊɪʙᴋᴀɴ ᴜꜱᴇʀ ᴊᴏɪɴ ᴄʜᴀɴɴᴇʟ ꜱᴇʙᴇʟᴜᴍ ᴍᴇɴɢᴀᴋꜱᴇꜱ ꜰɪʟᴇ. 
ᴍᴀꜱɪɴɢ-ᴍᴀꜱɪɴɢ ᴍᴇɴᴅᴜᴋᴜɴɢ ʜɪɴɢɢᴀ 6 ᴄʜᴀɴɴᴇʟ/ɢʀᴏᴜᴘ.

⚙️ ᴘᴇɴɢᴀᴛᴜʀᴀɴ ᴅɪʟᴀᴋᴜᴋᴀɴ ᴍᴇʟᴀʟᴜɪ ᴇɴᴠɪʀᴏɴᴍᴇɴᴛ ᴠᴀʀɪᴀʙʟᴇꜱ ᴏʟᴇʜ ᴏᴡɴᴇʀ.</blockquote>"""


BIOCHECK_HELP = """<b>\ud83d\udd12 Bio Check</b>

<blockquote expandable>Fitur untuk mendeteksi user yang memiliki link di bio Telegram-nya.
Pesan dari user tersebut akan otomatis dihapus tanpa penalti.
Berguna untuk mencegah spam promosi dari akun dengan bio berisi link mencurigakan. Admin group dikecualikan.

\ud83d\udccb <b>Command:</b>
\u2022 <code>/biocheck on</code> \u2014 Aktifkan
\u2022 <code>/biocheck off</code> \u2014 Nonaktifkan</blockquote>"""

NSFW_HELP = """<b>\ud83d\udd1e NSFW Protection</b>

<blockquote expandable>Fitur untuk mendeteksi konten NSFW (Not Safe For Work) secara otomatis menggunakan AI NudeNet.
Scan meliputi foto, sticker, GIF, dan thumbnail video. Konten yang terdeteksi akan langsung dihapus.
Admin group dikecualikan.

\ud83d\udccb <b>Command:</b>
\u2022 <code>/nsfw on</code> \u2014 Aktifkan
\u2022 <code>/nsfw off</code> \u2014 Nonaktifkan

\u26a0\ufe0f Memerlukan NudeNet terinstall di server.</blockquote>"""

COPYRIGHT_HELP = """<b>\u00a9\ufe0f Copyright Protection</b>

<blockquote expandable>Fitur untuk mendeteksi dan memblokir pesan forward dari channel.
Tersedia 2 mode: blacklist (channel tertentu) dan all (semua forward dari channel).

\ud83d\udccb <b>Command:</b>
\u2022 <code>/copyright on/off</code> \u2014 Toggle
\u2022 <code>/crmode blacklist</code> \u2014 Blokir channel tertentu
\u2022 <code>/crmode all</code> \u2014 Blokir semua forward
\u2022 <code>/addcr channel_id</code> \u2014 Tambah blacklist
\u2022 <code>/addcr</code> (reply forward) \u2014 Tambah dari reply
\u2022 <code>/delcr channel_id</code> \u2014 Hapus blacklist
\u2022 <code>/listcr</code> \u2014 Lihat blacklist</blockquote>"""

MASSREPORT_HELP = """<b>\ud83d\udea8 Mass Report Protection</b>

<blockquote expandable>Fitur untuk melindungi group dari serangan mass report terkoordinasi.
Bot akan mendeteksi pesan yang mengajak mass report dan menghapusnya otomatis.
Jika terdeteksi pola mass report (3+ pesan dalam 60 detik), bot akan mengirim peringatan ke group.

\ud83d\udccb <b>Command:</b>
\u2022 <code>/massreport on</code> \u2014 Aktifkan
\u2022 <code>/massreport off</code> \u2014 Nonaktifkan</blockquote>"""

try:
    ADMINS=[]
    for x in (os.environ.get("ADMINS", "0").split()):
        ADMINS.append(int(x))
except ValueError:
    raise Exception("Your Admins list does not contain valid integers.")
for owner in OWNER_IDS:
    if owner not in ADMINS:
        ADMINS.append(owner)

AUTO_DEL = os.environ.get("AUTO_DEL", "False")
DEL_TIMER = int(os.environ.get("DEL_TIMER", "3000"))
DEL_MSG = "<b>⏳ ꜰɪʟᴇ ɪɴɪ ᴀᴋᴀɴ ᴛᴇʀʜᴀᴘᴜꜱ ᴏᴛᴏᴍᴀᴛɪꜱ ᴅᴀʟᴀᴍ {time}. ꜱᴇɢᴇʀᴀ ꜰᴏʀᴡᴀʀᴅ ᴋᴇ ꜱᴀᴠᴇᴅ ᴍᴇꜱꜱᴀɢᴇꜱ ʏᴀ!</b>"
LOG_FILE_NAME = "filesharingbot.txt"
logging.basicConfig(level=logging.INFO, format="[%(asctime)s - %(levelname)s] - %(name)s - %(message)s", datefmt='%d-%b-%y %H:%M:%S', handlers=[RotatingFileHandler(LOG_FILE_NAME, maxBytes=50000000, backupCount=10), logging.StreamHandler()])
logging.getLogger("pyrogram").setLevel(logging.WARNING)
def LOGGER(name: str) -> logging.Logger:
    return logging.getLogger(name)
