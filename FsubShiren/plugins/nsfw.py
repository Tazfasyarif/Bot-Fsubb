import os, asyncio, tempfile, logging
from pyrogram import Client, filters
from pyrogram.types import Message
from pyrogram.enums import ChatMemberStatus, ParseMode, ChatType, MessageMediaType

from bot import Bot
from database.database import dbclient
from config import DB_NAME

logger = logging.getLogger(__name__)

nsfw_db = dbclient[DB_NAME]
nsfw_col = nsfw_db["nsfw_settings"]

# Lazy load NudeNet
_detector = None

def get_detector():
    global _detector
    if _detector is None:
        try:
            from nudenet import NudeDetector
            logger.info("Loading NudeNet model...")
            _detector = NudeDetector()
            logger.info("NudeNet model loaded successfully!")
        except ImportError:
            logger.error("NudeNet not installed! Run: pip install nudenet")
            return None
        except Exception as e:
            logger.error(f"NudeNet init failed: {e}")
            return None
    return _detector

NSFW_LABELS = {
    "FEMALE_BREAST_EXPOSED", "FEMALE_GENITALIA_EXPOSED",
    "MALE_GENITALIA_EXPOSED", "BUTTOCKS_EXPOSED", "ANUS_EXPOSED",
}
NSFW_THRESHOLD = 0.6

async def is_group_admin(client, chat_id, user_id):
    try:
        member = await client.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except:
        return False

def is_nsfw_on(chat_id):
    data = nsfw_col.find_one({"_id": chat_id})
    return data and data.get("enabled", False)

def set_nsfw(chat_id, enabled):
    nsfw_col.update_one({"_id": chat_id}, {"$set": {"enabled": enabled}}, upsert=True)

def check_nsfw(file_path):
    detector = get_detector()
    if not detector:
        return False
    try:
        detections = detector.detect(file_path)
        for d in detections:
            if d.get("class") in NSFW_LABELS and d.get("score", 0) >= NSFW_THRESHOLD:
                return True
    except Exception as e:
        logger.error(f"NSFW check error: {e}")
    return False


@Bot.on_message(filters.command("nsfw") & filters.group)
async def toggle_nsfw(client: Client, message: Message):
    try:
        chat_id = message.chat.id

        # FIX: Handle anonymous admin (from_user is None)
        if not message.from_user:
            await message.reply(
                "\u26a0\ufe0f <b>Command ini tidak bisa digunakan dalam mode anonymous!</b>\n"
                "Matikan anonymous admin terlebih dahulu, lalu coba lagi.",
                parse_mode=ParseMode.HTML
            )
            return

        user_id = message.from_user.id
        if not await is_group_admin(client, chat_id, user_id):
            await message.reply("\u26a0\ufe0f Command ini hanya untuk admin!")
            return

        if len(message.command) < 2:
            status = "\u2705 Aktif" if is_nsfw_on(chat_id) else "\u274c Nonaktif"
            await message.reply(
                f"\ud83d\udd1e <b>NSFW Protection:</b> {status}\n\n"
                f"<code>/nsfw on</code> atau <code>/nsfw off</code>",
                parse_mode=ParseMode.HTML
            )
            return

        action = message.command[1].lower()
        if action == "on":
            det = get_detector()
            if not det:
                await message.reply(
                    "\u274c <b>NudeNet belum terinstall atau gagal dimuat!</b>\n"
                    "Jalankan: <code>pip install nudenet</code>\n"
                    "Pastikan server memiliki RAM cukup untuk model AI.",
                    parse_mode=ParseMode.HTML
                )
                return
            set_nsfw(chat_id, True)
            await message.reply(
                "\ud83d\udd1e <b>NSFW Protection diaktifkan!</b>\n\n"
                "Gambar, sticker, GIF, dan video akan di-scan otomatis.",
                parse_mode=ParseMode.HTML
            )
        elif action == "off":
            set_nsfw(chat_id, False)
            await message.reply(
                "\ud83d\udd1e <b>NSFW Protection dinonaktifkan!</b>",
                parse_mode=ParseMode.HTML
            )
        else:
            await message.reply(
                "\u26a0\ufe0f <code>/nsfw on</code> atau <code>/nsfw off</code>",
                parse_mode=ParseMode.HTML
            )
    except Exception as e:
        logger.error(f"NSFW toggle error in chat {message.chat.id}: {e}", exc_info=True)
        try:
            await message.reply("\u274c <b>Terjadi error!</b> Cek log bot untuk detail.")
        except:
            pass


@Bot.on_message(filters.group & (filters.photo | filters.sticker | filters.animation | filters.video) & ~filters.service, group=4)
async def nsfw_handler(client: Client, message: Message):
    # FIX: Handle messages without from_user (anonymous, channel posts in groups)
    if not message.chat or not message.from_user:
        return

    chat_id = message.chat.id
    user_id = message.from_user.id

    if not is_nsfw_on(chat_id):
        return
    if message.from_user.is_bot:
        return
    if await is_group_admin(client, chat_id, user_id):
        return
    if not get_detector():
        return

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
            tmp_path = tmp.name

        if message.photo:
            await client.download_media(message.photo.file_id, file_name=tmp_path)
        elif message.sticker and not message.sticker.is_animated and not message.sticker.is_video:
            await client.download_media(message.sticker.file_id, file_name=tmp_path)
        elif message.animation:
            await client.download_media(message.animation.file_id, file_name=tmp_path)
        elif message.video and message.video.thumbs:
            await client.download_media(message.video.thumbs[0].file_id, file_name=tmp_path)
        else:
            return

        loop = asyncio.get_running_loop()
        is_nsfw = await loop.run_in_executor(None, check_nsfw, tmp_path)

        if is_nsfw:
            try:
                await message.delete()
                await client.send_message(chat_id,
                    f"\ud83d\udd1e <b>NSFW terdeteksi!</b>\nPesan dari {message.from_user.mention} dihapus otomatis.",
                    parse_mode=ParseMode.HTML)
            except Exception as e:
                logger.error(f"Failed to delete NSFW message: {e}")
    except Exception as e:
        logger.error(f"NSFW handler error: {e}", exc_info=True)
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)
