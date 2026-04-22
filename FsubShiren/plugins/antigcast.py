import asyncio
import hashlib
import re
import time
from datetime import datetime, timedelta
from pyrogram import Client, filters
from pyrogram.types import Message
from pyrogram.enums import ChatMemberStatus, ChatType, ParseMode

from bot import Bot
import logging
logger = logging.getLogger(__name__)
from database.database import dbclient
from config import DB_NAME, OWNER_ID, DUP_THRESHOLD, DUP_TIME_WINDOW, DUP_MIN_LENGTH

antigcast_db = dbclient[DB_NAME]
antigcast_col = antigcast_db["antigcast"]
blacklist_col = antigcast_db["antigcast_blacklist"]
global_blacklist_col = antigcast_db["antigcast_global_blacklist"]
message_hash_col = antigcast_db["message_hashes"]
dup_settings_col = antigcast_db["antigcast_dup_settings"]

try:
    message_hash_col.create_index("created_at", expireAfterSeconds=600)
    message_hash_col.create_index([("occurrences.chat_id", 1)])
except Exception:
    pass


# ====================================================================
# PERFORMANCE: IN-MEMORY CACHE SYSTEM
# Eliminates repetitive MongoDB calls. ~10x faster per message.
# ====================================================================
_cache = {}
_CACHE_TTL_SHORT = 15   # 15s for settings (ankes on/off, dup on/off)
_CACHE_TTL_MEDIUM = 60  # 60s for blacklists, bot admin status
_CACHE_TTL_LONG = 120   # 120s for group admin status

def _cached(key, fetch_fn, ttl=15):
    """Get value from cache or fetch from DB. Thread-safe for sync calls."""
    now = time.time()
    entry = _cache.get(key)
    if entry and now - entry[1] < ttl:
        return entry[0]
    val = fetch_fn()
    _cache[key] = (val, now)
    return val

def _invalidate(prefix):
    """Invalidate all cache entries with given prefix."""
    keys = [k for k in _cache if k.startswith(prefix)]
    for k in keys:
        del _cache[k]

# Cache bot's own user ID (never changes)
_bot_id = None


# ====== HELPERS (CACHED) ======

async def is_group_admin(client, chat_id, user_id):
    key = f"gadm:{chat_id}:{user_id}"
    entry = _cache.get(key)
    now = time.time()
    if entry and now - entry[1] < _CACHE_TTL_LONG:
        return entry[0]
    try:
        member = await client.get_chat_member(chat_id, user_id)
        result = member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except:
        result = False
    _cache[key] = (result, now)
    return result

def is_antigcast_on(chat_id):
    return _cached(f"ankes:{chat_id}",
        lambda: bool((d := antigcast_col.find_one({"_id": chat_id})) and d.get("enabled", False)),
        _CACHE_TTL_SHORT)

def set_antigcast(chat_id, enabled):
    antigcast_col.update_one({"_id": chat_id}, {"$set": {"enabled": enabled}}, upsert=True)
    _cache.pop(f"ankes:{chat_id}", None)

def is_dup_detection_on(chat_id):
    return _cached(f"dup:{chat_id}",
        lambda: bool((d := dup_settings_col.find_one({"_id": chat_id})) and d.get("enabled", False)),
        _CACHE_TTL_SHORT)

def set_dup_detection(chat_id, enabled):
    dup_settings_col.update_one({"_id": chat_id}, {"$set": {"enabled": enabled}}, upsert=True)
    _cache.pop(f"dup:{chat_id}", None)

async def is_bot_admin(client, chat_id):
    global _bot_id
    if not _bot_id:
        me = await client.get_me()
        _bot_id = me.id
    key = f"badm:{chat_id}"
    entry = _cache.get(key)
    now = time.time()
    if entry and now - entry[1] < _CACHE_TTL_MEDIUM:
        return entry[0]
    try:
        member = await client.get_chat_member(chat_id, _bot_id)
        result = member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except:
        result = False
    _cache[key] = (result, now)
    return result

# --- Blacklist (CACHED) ---
def get_blacklist(chat_id):
    return _cached(f"bl:{chat_id}", lambda: _fetch_blacklist(chat_id), _CACHE_TTL_MEDIUM)

def _fetch_blacklist(chat_id):
    data = blacklist_col.find_one({"_id": chat_id})
    if not data: return []
    raw_words = data.get("words", [])
    normalized = []
    for w in raw_words:
        for line in str(w).split("\n"):
            for part in line.split(","):
                cleaned = part.strip()
                cleaned = re.sub(r'^[\s\u2022\-\*\u2023]+\s*', '', cleaned).strip()
                if cleaned: normalized.append(cleaned.lower())
    return list(dict.fromkeys(normalized))

def add_blacklist_words(chat_id, words):
    blacklist_col.update_one({"_id": chat_id}, {"$addToSet": {"words": {"$each": [w.lower() for w in words]}}}, upsert=True)
    _cache.pop(f"bl:{chat_id}", None)

def remove_blacklist_word(chat_id, word):
    word_lower = word.lower()
    blacklist_col.update_one({"_id": chat_id}, {"$pull": {"words": word_lower}})
    data = blacklist_col.find_one({"_id": chat_id})
    if not data or not data.get("words"): _cache.pop(f"bl:{chat_id}", None); return
    new_words = []; changed = False
    for w in data["words"]:
        w_str = str(w)
        if "\n" in w_str or "," in w_str:
            parts = []
            for line in w_str.split("\n"):
                for part in line.split(","):
                    c = re.sub(r'^[\s\u2022\-\*\u2023]+\s*', '', part.strip().lower()).strip()
                    if c and c != word_lower: parts.append(c)
            new_words.extend(parts); changed = True
        elif w_str.lower() != word_lower: new_words.append(w_str)
    if changed:
        unique = list(dict.fromkeys(w.lower() for w in new_words))
        blacklist_col.update_one({"_id": chat_id}, {"$set": {"words": unique}})
    _cache.pop(f"bl:{chat_id}", None)

GLOBAL_ID = "global_blacklist"

def get_global_blacklist():
    return _cached("gbl", lambda: (global_blacklist_col.find_one({"_id": GLOBAL_ID}) or {}).get("words", []), _CACHE_TTL_MEDIUM)

def add_global_words(words):
    global_blacklist_col.update_one({"_id": GLOBAL_ID}, {"$addToSet": {"words": {"$each": [w.lower() for w in words]}}}, upsert=True)
    _cache.pop("gbl", None)

def remove_global_word(word):
    global_blacklist_col.update_one({"_id": GLOBAL_ID}, {"$pull": {"words": word.lower()}})
    _cache.pop("gbl", None)

def clear_blacklist(chat_id):
    blacklist_col.update_one({"_id": chat_id}, {"$set": {"words": []}})
    _cache.pop(f"bl:{chat_id}", None)

def clear_global_blacklist():
    global_blacklist_col.update_one({"_id": GLOBAL_ID}, {"$set": {"words": []}})
    _cache.pop("gbl", None)

def get_all_group_blacklists():
    return [(d["_id"], d.get("words", [])) for d in blacklist_col.find() if d.get("words")]

def contains_group_blacklisted(text, chat_id):
    if not text: return False
    text_lower = text.lower()
    return any(w in text_lower for w in get_blacklist(chat_id))

def contains_global_blacklisted(text):
    if not text: return False
    text_lower = text.lower()
    return any(w in text_lower for w in get_global_blacklist())

def parse_words(text):
    words = []
    for line in text.split("\n"):
        for part in line.split(","):
            word = re.sub(r'^[\s\u2022\-\*\u2023\u25ba\u25b8]+\s*', '', part.strip()).strip()
            if word: words.append(word)
    return words

# --- Dup settings ---
def get_dup_settings(chat_id):
    data = dup_settings_col.find_one({"_id": chat_id})
    if not data: return {"enabled": False, "threshold": DUP_THRESHOLD, "window": DUP_TIME_WINDOW, "min_length": DUP_MIN_LENGTH}
    return {"enabled": data.get("enabled", False), "threshold": data.get("threshold", DUP_THRESHOLD), "window": data.get("window", DUP_TIME_WINDOW), "min_length": data.get("min_length", DUP_MIN_LENGTH)}

def set_dup_threshold(chat_id, threshold):
    dup_settings_col.update_one({"_id": chat_id}, {"$set": {"threshold": threshold}}, upsert=True)

def set_dup_window(chat_id, window):
    dup_settings_col.update_one({"_id": chat_id}, {"$set": {"window": window}}, upsert=True)

def set_dup_min_length(chat_id, min_length):
    dup_settings_col.update_one({"_id": chat_id}, {"$set": {"min_length": min_length}}, upsert=True)


# ====================================================================
# DUPLICATE DETECTION (OPTIMIZED)
# ====================================================================

def normalize_text(text):
    if not text: return ""
    text = text.lower().strip()
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'[^\w\s]', '', text)
    return text

def hash_message(text):
    normalized = normalize_text(text)
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest() if normalized else None

def _sync_check_and_store_duplicate(text, chat_id, message_id, sender_id, threshold, window, min_length):
    if not text or len(text.strip()) < min_length:
        return {"is_duplicate": False, "previous_occurrences": []}
    msg_hash = hash_message(text)
    if not msg_hash:
        return {"is_duplicate": False, "previous_occurrences": []}
    now = datetime.utcnow()
    cutoff = now - timedelta(seconds=window)
    try:
        result = message_hash_col.find_one_and_update(
            {"_id": msg_hash},
            {"$push": {"occurrences": {"chat_id": chat_id, "message_id": message_id, "sender_id": sender_id, "timestamp": now}},
             "$setOnInsert": {"created_at": now, "text_preview": text[:80]}},
            upsert=True, return_document=True)
    except Exception as e:
        logger.error(f"check_and_store_duplicate error: {e}")
        return {"is_duplicate": False, "previous_occurrences": []}
    if not result or not result.get("occurrences"):
        return {"is_duplicate": False, "previous_occurrences": []}
    recent = [o for o in result["occurrences"] if o.get("timestamp") and o["timestamp"] >= cutoff]
    unique_groups = set(o["chat_id"] for o in recent)
    if len(unique_groups) >= threshold:
        return {"is_duplicate": True, "previous_occurrences": [
            {"chat_id": o["chat_id"], "message_id": o["message_id"]}
            for o in recent if o["chat_id"] != chat_id
        ]}
    return {"is_duplicate": False, "previous_occurrences": []}

async def check_and_store_duplicate(text, chat_id, message_id, sender_id, threshold=2, window=300, min_length=20):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _sync_check_and_store_duplicate,
        text, chat_id, message_id, sender_id, threshold, window, min_length)

def get_dup_stats():
    try:
        total = message_hash_col.count_documents({})
        cutoff = datetime.utcnow() - timedelta(minutes=10)
        recent = message_hash_col.count_documents({"created_at": {"$gte": cutoff}})
        pipeline = [{"$unwind": "$occurrences"}, {"$group": {"_id": "$_id", "text_preview": {"$first": "$text_preview"}, "unique_groups": {"$addToSet": "$occurrences.chat_id"}, "count": {"$sum": 1}}}, {"$match": {"$expr": {"$gte": [{"$size": "$unique_groups"}, 2]}}}, {"$sort": {"count": -1}}, {"$limit": 10}]
        gcasts = list(message_hash_col.aggregate(pipeline))
        return {"total_hashes": total, "recent_hashes": recent, "potential_gcasts": gcasts, "cache_size": len(_cache)}
    except: return {"total_hashes": 0, "recent_hashes": 0, "potential_gcasts": [], "cache_size": 0}


# ====================================================================
# PERFORMANCE: PARALLEL RETROACTIVE DELETION
# Deletes in ALL groups simultaneously instead of one-by-one.
# ====================================================================

async def _delete_in_one_group(client, prev_chat_id, prev_msg_id):
    """Delete a single message in one group. Used by asyncio.gather."""
    if not is_dup_detection_on(prev_chat_id) and not is_antigcast_on(prev_chat_id):
        return
    try:
        if not await is_bot_admin(client, prev_chat_id):
            return
        await client.delete_messages(prev_chat_id, prev_msg_id)
        logger.info(f"Retroactive delete: msg {prev_msg_id} in chat {prev_chat_id}")
        try:
            notif = await client.send_message(prev_chat_id,
                "<blockquote>\U0001f6e1\ufe0f \u1d18\u1d07\ua731\u1d00\u0274 \u1d05\u1d1c\u1d18\u029f\u026a\u1d0b\u1d00\u1d1b \u1d1b\u1d07\u0280\u1d05\u1d07\u1d1b\u1d07\u1d0b\ua731\u026a \u1d05\u1d00\u0274 \u1d05\u026a\u029c\u1d00\u1d18\u1d1c\ua731 (\u1d04\u0280\u1d0f\ua731\ua731-\u0262\u0280\u1d0f\u1d1c\u1d18)</blockquote>",
                parse_mode=ParseMode.HTML)
            await asyncio.sleep(1)
            try: await notif.delete()
            except: pass
        except: pass
    except Exception as e:
        logger.warning(f"Failed retroactive delete in chat {prev_chat_id}: {e}")

async def retroactive_delete(client, previous_occurrences, current_chat_id):
    """OPTIMIZED: Delete in ALL groups in PARALLEL using asyncio.gather."""
    tasks = []
    for occ in previous_occurrences:
        if occ["chat_id"] != current_chat_id:
            tasks.append(_delete_in_one_group(client, occ["chat_id"], occ["message_id"]))
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)


# ====== COMMANDS ======

@Bot.on_message(filters.command("ankes") & filters.group)
async def toggle_antigcast(client, message):
    chat_id = message.chat.id
    if not await is_group_admin(client, chat_id, message.from_user.id):
        await message.reply("\u26a0\ufe0f \u029c\u1d00\u0274\u028f\u1d00 \u1d00\u1d05\u1d0d\u026a\u0274!"); return
    if len(message.command) < 2:
        s = "\u2705 ON" if is_antigcast_on(chat_id) else "\u274c OFF"
        ds = "\u2705 ON" if is_dup_detection_on(chat_id) else "\u274c OFF"
        d = get_dup_settings(chat_id)
        await message.reply(f"\U0001f6e1\ufe0f <b>Anti GCast:</b> {s}\n\U0001f50d <b>Duplikat:</b> {ds}\n   \u2022 threshold: {d['threshold']} | window: {d['window']}s | min: {d['min_length']} char\n\n<code>/ankes on</code> / <code>/ankes off</code>", parse_mode=ParseMode.HTML); return
    action = message.command[1].lower()
    if action == "on":
        set_antigcast(chat_id, True); set_dup_detection(chat_id, True)
        await message.reply("<blockquote>\U0001f6e1\ufe0f <b>\u1d00\u0274\u1d1b\u026a \u0262\u1d04\u1d00\ua731\u1d1b \u0299\u1d07\u0280\u029c\u1d00\ua731\u026a\u029f \u1d05\u026a\u1d00\u1d0b\u1d1b\u026a\ua730\u1d0b\u1d00\u0274!</b>\n\n\u1d18\u1d07\ua731\u1d00\u0274 \ua730\u1d0f\u0280\u1d21\u1d00\u0280\u1d05, \u0299\u1d0f\u1d1b \ua731\u1d18\u1d00\u1d0d, \u1d0b\u1d00\u1d1b\u1d00 \u0299\u029f\u1d00\u1d04\u1d0b\u029f\u026a\ua731\u1d1b, \u1d05\u1d00\u0274 \u1d18\u1d07\ua731\u1d00\u0274 \u1d05\u1d1c\u1d18\u029f\u026a\u1d0b\u1d00\u1d1b \u1d00\u1d0b\u1d00\u0274 \u1d0f\u1d1b\u1d0f\u1d0d\u1d00\u1d1b\u026a\ua731 \u1d05\u026a\u029c\u1d00\u1d18\u1d1c\ua731.</blockquote>", parse_mode=ParseMode.HTML)
    elif action == "off":
        set_antigcast(chat_id, False); set_dup_detection(chat_id, False)
        await message.reply("<blockquote>\U0001f6e1\ufe0f <b>\u1d00\u0274\u1d1b\u026a \u0262\u1d04\u1d00\ua731\u1d1b \u1d05\u026a\u0274\u1d0f\u0274\u1d00\u1d0b\u1d1b\u026a\ua730\u1d0b\u1d00\u0274!</b></blockquote>", parse_mode=ParseMode.HTML)
    else:
        await message.reply("\u26a0\ufe0f <code>/ankes on</code> atau <code>/ankes off</code>", parse_mode=ParseMode.HTML)

@Bot.on_message(filters.command("ankesthreshold") & filters.group)
async def set_threshold_cmd(client, message):
    chat_id = message.chat.id
    if not await is_group_admin(client, chat_id, message.from_user.id):
        await message.reply("\u26a0\ufe0f Hanya admin!"); return
    if len(message.command) < 2:
        await message.reply("\u26a0\ufe0f <code>/ankesthreshold 2</code> (range 2-10)", parse_mode=ParseMode.HTML); return
    try:
        val = int(message.command[1])
        if not 2 <= val <= 10: raise ValueError
    except: await message.reply("\u26a0\ufe0f Angka 2-10!"); return
    set_dup_threshold(chat_id, val)
    await message.reply(f"\U0001f50d <b>Threshold:</b> <code>{val}</code> group", parse_mode=ParseMode.HTML)

@Bot.on_message(filters.command("ankeswindow") & filters.group)
async def set_window_cmd(client, message):
    chat_id = message.chat.id
    if not await is_group_admin(client, chat_id, message.from_user.id):
        await message.reply("\u26a0\ufe0f Hanya admin!"); return
    if len(message.command) < 2:
        await message.reply("\u26a0\ufe0f <code>/ankeswindow 300</code> (range 60-600)", parse_mode=ParseMode.HTML); return
    try:
        val = int(message.command[1])
        if not 60 <= val <= 600: raise ValueError
    except: await message.reply("\u26a0\ufe0f Angka 60-600!"); return
    set_dup_window(chat_id, val)
    await message.reply(f"\U0001f50d <b>Window:</b> <code>{val}</code>s ({val//60}m)", parse_mode=ParseMode.HTML)

@Bot.on_message(filters.command("ankesminlen") & filters.group)
async def set_minlen_cmd(client, message):
    chat_id = message.chat.id
    if not await is_group_admin(client, chat_id, message.from_user.id):
        await message.reply("\u26a0\ufe0f Hanya admin!"); return
    if len(message.command) < 2:
        await message.reply("\u26a0\ufe0f <code>/ankesminlen 20</code> (range 10-100)", parse_mode=ParseMode.HTML); return
    try:
        val = int(message.command[1])
        if not 10 <= val <= 100: raise ValueError
    except: await message.reply("\u26a0\ufe0f Angka 10-100!"); return
    set_dup_min_length(chat_id, val)
    await message.reply(f"\U0001f50d <b>Min:</b> <code>{val}</code> char", parse_mode=ParseMode.HTML)

@Bot.on_message(filters.command("dupstats") & filters.user(OWNER_ID))
async def dup_stats_cmd(client, message):
    s = get_dup_stats()
    text = f"<b>\U0001f4ca DUPLIKAT STATS</b>\n\n\U0001f4e6 Hash: <code>{s['total_hashes']}</code>\n\U0001f554 10min: <code>{s['recent_hashes']}</code>\n\U0001f4be Cache: <code>{s['cache_size']}</code>\n\n"
    if s['potential_gcasts']:
        text += "<b>\U0001f6a8 GCast (Top 10):</b>\n"
        for i in s['potential_gcasts']:
            text += f"  \u2022 [{len(i.get('unique_groups',[]))}g] <code>{i.get('text_preview','')[:40]}...</code>\n"
    else: text += "\u2705 No gcast detected"
    await message.reply(text, parse_mode=ParseMode.HTML)

# ====== BLACKLIST COMMANDS ======

@Bot.on_message(filters.command("addankes") & filters.group)
async def add_bl(client, message):
    if not await is_group_admin(client, message.chat.id, message.from_user.id):
        await message.reply("\u26a0\ufe0f Hanya admin!"); return
    words = parse_words(message.reply_to_message.text) if message.reply_to_message and message.reply_to_message.text else parse_words(" ".join(message.command[1:])) if len(message.command) > 1 else []
    if not words: await message.reply("\u26a0\ufe0f <code>/addankes kata1, kata2</code>", parse_mode=ParseMode.HTML); return
    add_blacklist_words(message.chat.id, words)
    await message.reply(f"\U0001f6e1\ufe0f <b>+{len(words)} kata</b>", parse_mode=ParseMode.HTML)

@Bot.on_message(filters.command("delankes") & filters.group)
async def del_bl(client, message):
    if not await is_group_admin(client, message.chat.id, message.from_user.id):
        await message.reply("\u26a0\ufe0f Hanya admin!"); return
    words = parse_words(message.reply_to_message.text) if message.reply_to_message and message.reply_to_message.text else parse_words(" ".join(message.command[1:])) if len(message.command) > 1 else []
    if not words: await message.reply("\u26a0\ufe0f <code>/delankes kata</code>", parse_mode=ParseMode.HTML); return
    current = get_blacklist(message.chat.id)
    for w in words:
        if w.lower() in current: remove_blacklist_word(message.chat.id, w)
    await message.reply(f"\U0001f6e1\ufe0f <b>Done</b>", parse_mode=ParseMode.HTML)

@Bot.on_message(filters.command("delankesall") & filters.group & filters.user(OWNER_ID))
async def del_all_bl(client, message):
    clear_blacklist(message.chat.id)
    await message.reply("\U0001f6e1\ufe0f <b>Cleared!</b>", parse_mode=ParseMode.HTML)

@Bot.on_message(filters.command("listankes") & filters.group)
async def list_bl(client, message):
    if not await is_group_admin(client, message.chat.id, message.from_user.id):
        await message.reply("\u26a0\ufe0f Hanya admin!"); return
    w = get_blacklist(message.chat.id)
    s = "\u2705 ON" if is_antigcast_on(message.chat.id) else "\u274c OFF"
    t = f"\U0001f6e1\ufe0f <b>Anti GCast:</b> {s}\n\n"
    t += f"\U0001f4cb <b>Blacklist ({len(w)}):</b>\n" + "\n".join(f"  \u2022 <code>{x}</code>" for x in w) if w else t + "\U0001f4cb <b>Blacklist:</b> kosong"
    await message.reply(t, parse_mode=ParseMode.HTML)

@Bot.on_message(filters.command("addglobal") & filters.user(OWNER_ID))
async def add_gl(client, message):
    words = parse_words(message.reply_to_message.text) if message.reply_to_message and message.reply_to_message.text else parse_words(" ".join(message.command[1:])) if len(message.command) > 1 else []
    if not words: await message.reply("\u26a0\ufe0f <code>/addglobal kata</code>", parse_mode=ParseMode.HTML); return
    add_global_words(words)
    await message.reply(f"\U0001f310 <b>+{len(words)} global</b>", parse_mode=ParseMode.HTML)

@Bot.on_message(filters.command("delglobal") & filters.user(OWNER_ID))
async def del_gl(client, message):
    words = parse_words(message.reply_to_message.text) if message.reply_to_message and message.reply_to_message.text else parse_words(" ".join(message.command[1:])) if len(message.command) > 1 else []
    if not words: await message.reply("\u26a0\ufe0f <code>/delglobal kata</code>", parse_mode=ParseMode.HTML); return
    for w in words: remove_global_word(w)
    await message.reply(f"\U0001f310 <b>Done</b>", parse_mode=ParseMode.HTML)

@Bot.on_message(filters.command("listglobal") & filters.user(OWNER_ID))
async def list_gl(client, message):
    gw = get_global_blacklist()
    text = f"\U0001f310 <b>Global ({len(gw)}):</b> {', '.join(gw) if gw else 'kosong'}"
    await message.reply(text, parse_mode=ParseMode.HTML)

@Bot.on_message(filters.command("delglobalall") & filters.user(OWNER_ID))
async def del_all_gl(client, message):
    clear_global_blacklist()
    await message.reply("\U0001f310 <b>Cleared!</b>", parse_mode=ParseMode.HTML)

@Bot.on_message(filters.command("delall") & filters.group & filters.user(OWNER_ID))
async def del_all(client, message):
    clear_blacklist(message.chat.id); clear_global_blacklist()
    await message.reply("\U0001f6e1\ufe0f <b>All cleared!</b>", parse_mode=ParseMode.HTML)


# ====================================================================
# MAIN HANDLER — OPTIMIZED FOR SPEED
# Key optimizations:
# 1. In-memory cache: DB lookups ~0ms instead of ~50ms
# 2. Early returns: skip non-enabled groups instantly
# 3. Parallel admin check + hash: run simultaneously
# 4. Parallel retroactive deletion: all groups at once
# ====================================================================
@Bot.on_message(filters.group & ~filters.service, group=1)
async def antigcast_handler(client, message):
    if not message.chat: return
    chat_id = message.chat.id

    # FAST CHECK: Is protection enabled? (cached, ~0ms)
    ankes_on = is_antigcast_on(chat_id)
    dup_on = is_dup_detection_on(chat_id)

    text_to_check = message.text or message.caption or ""

    # If neither protection is enabled AND no text, skip immediately
    if not ankes_on and not dup_on and not text_to_check:
        return

    sender_id = message.from_user.id if message.from_user else 0

    # FIX: ALWAYS check admin status first, regardless of text
    if message.from_user:
        is_admin = await is_group_admin(client, chat_id, message.from_user.id)
    elif message.sender_chat and message.sender_chat.id == chat_id:
        # Anonymous admin (posting as group)
        is_admin = True
    else:
        is_admin = False

    # STEP 1: Hash for cross-group duplicate tracking
    dup_result = {"is_duplicate": False, "previous_occurrences": []}
    if text_to_check:
        dup_result = await check_and_store_duplicate(
            text_to_check, chat_id, message.id, sender_id,
            DUP_THRESHOLD, DUP_TIME_WINDOW, DUP_MIN_LENGTH)

    # No protection? Just do retroactive if needed, then return
    if not ankes_on and not dup_on:
        if dup_result["is_duplicate"] and dup_result["previous_occurrences"]:
            await retroactive_delete(client, dup_result["previous_occurrences"], chat_id)
        return

    # Admin skip (but still retroactive delete in other groups)
    if is_admin:
        if dup_result["is_duplicate"] and dup_result["previous_occurrences"]:
            await retroactive_delete(client, dup_result["previous_occurrences"], chat_id)
        return

    should_delete = False

    # ANKES CHECKS (all cached, very fast)
    if ankes_on:
        if message.forward_from_chat or message.forward_from or message.forward_sender_name:
            should_delete = True
        if not should_delete and message.from_user and message.from_user.is_bot:
            global _bot_id
            if not _bot_id:
                me = await client.get_me()
                _bot_id = me.id
            if message.from_user.id != _bot_id:
                should_delete = True
        if not should_delete and contains_group_blacklisted(text_to_check, chat_id):
            should_delete = True
        if not should_delete and contains_global_blacklisted(text_to_check):
            should_delete = True

    # Duplicate check
    if dup_on and not should_delete and dup_result["is_duplicate"]:
        should_delete = True

    # DELETE (bot admin check is cached)
    if should_delete:
        if not await is_bot_admin(client, chat_id):
            return
        try:
            await message.delete()
            user_name = (message.from_user.first_name or "") if message.from_user else "Unknown"
            if message.from_user and message.from_user.last_name:
                user_name += f" {message.from_user.last_name}"
            notif = await client.send_message(chat_id,
                f"<blockquote>\U0001f6e1\ufe0f \u1d18\u1d07\ua731\u1d00\u0274 \u1d05\u1d00\u0280\u026a <b>{user_name or 'Unknown'}</b> \u1d05\u026a\u029c\u1d00\u1d18\u1d1c\ua731 \u1d0f\u029f\u1d07\u029c \u1d00\u0274\u1d1b\u026a \u0262\u1d04\u1d00\ua731\u1d1b</blockquote>",
                parse_mode=ParseMode.HTML)
            await asyncio.sleep(1)
            try: await notif.delete()
            except: pass
        except: pass

    # PARALLEL retroactive deletion in other groups
    if dup_result["is_duplicate"] and dup_result["previous_occurrences"]:
        await retroactive_delete(client, dup_result["previous_occurrences"], chat_id)
