#(©)Codexbotz
#Custom FSUB by Cody/CodeWords
#🎨 Colored Buttons Engine v13.2 - Instant colors + proper Message return

from aiohttp import web
from plugins import web_server
import pyrogram.utils
from pyromod import listen
from pyrogram import Client
from pyrogram.enums import ParseMode
from pyrogram.types import InlineKeyboardMarkup
import sys, os, json, re, logging, aiohttp
from datetime import datetime
from config import (API_HASH, APP_ID, LOGGER, TG_BOT_TOKEN, TG_BOT_WORKERS,
    FSUB_START_CHANNELS, FSUB_LINK_CHANNELS, CHANNEL_ID, PORT)

pyrogram.utils.MIN_CHANNEL_ID = -1009147483647
_log = logging.getLogger("Bot.colored")

# ================================================================
# 🎨 COLORED BUTTON ENGINE v13.2
# Strategy: Send via Bot API with colors (instant), then fetch
# proper Message object via get_messages(). Best of both worlds.
# ================================================================

_RED = {"❌","Tutup","Close","close","CLOSE","🔙","Back","back",
    "⏹","Stop","stop","🔴","✘","✕","✖","Delete","Hapus","Cancel","Batal",
    "\U0001d672\U0001d67b\U0001d67e\U0001d682\U0001d674"}
_GREEN = {"⬅️","➡️","⬅","➡","Prev","Next","《","》","⇱",
    "▶️","⏸","🔁","⏭","▶","⏯","Resume","Pause","Replay","Skip",
    "◁","▷","◀","Menu","Commands","Session","Generate",
    "🔎","🪄","⚙️","✅","🏠","Home","home","Kembali"}

_aio_session = None
_UNQUOTED_HREF_RE = re.compile(r'<a\s+href=([^"\'\s>][^\s>]*)', re.IGNORECASE)

def _fix_html(text):
    if not text: return text
    return _UNQUOTED_HREF_RE.sub(r'<a href="\1"', text)

def _style(text):
    t = text.strip()
    if t in _RED: return "danger"
    if t in _GREEN: return "success"
    for p in _RED:
        if p in t: return "danger"
    for p in _GREEN:
        if p in t: return "success"
    return "primary"

def _colored_kb(rm):
    if not isinstance(rm, InlineKeyboardMarkup): return None
    rows = getattr(rm, "inline_keyboard", None)
    if not rows: return None
    colored = []
    for row in rows:
        cr = []
        for b in row:
            raw = {"text": b.text}
            if getattr(b, "callback_data", None): raw["callback_data"] = b.callback_data
            if getattr(b, "url", None): raw["url"] = b.url
            if getattr(b, "web_app", None): raw["web_app"] = {"url": b.web_app.url}
            if getattr(b, "switch_inline_query", None) is not None: raw["switch_inline_query"] = b.switch_inline_query
            if getattr(b, "switch_inline_query_current_chat", None) is not None: raw["switch_inline_query_current_chat"] = b.switch_inline_query_current_chat
            if getattr(b, "user_id", None): raw["url"] = f"tg://user?id={b.user_id}"
            raw["style"] = _style(b.text)
            cr.append(raw)
        colored.append(cr)
    return {"inline_keyboard": colored}

def _pm(pm):
    if pm is None: return None
    s = str(pm).lower()
    if "html" in s: return "HTML"
    if "markdown" in s or "md" in s: return "Markdown"
    return None

async def _get_session():
    global _aio_session
    if _aio_session is None or _aio_session.closed:
        _aio_session = aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(limit=20, limit_per_host=10, ttl_dns_cache=300, keepalive_timeout=30),
            timeout=aiohttp.ClientTimeout(total=15))
    return _aio_session

async def _api_json(token, method, payload):
    try:
        session = await _get_session()
        async with session.post(f"https://api.telegram.org/bot{token}/{method}", json=payload) as r:
            result = await r.json()
            return result if result.get("ok") else None
    except: return None

async def _api_form(token, method, fields, file_field=None, file_path=None):
    try:
        form = aiohttp.FormData()
        for k, v in fields.items():
            form.add_field(k, json.dumps(v) if isinstance(v, (dict, list)) else str(v))
        if file_field and file_path:
            form.add_field(file_field, open(file_path, "rb"), filename=os.path.basename(file_path))
        session = await _get_session()
        async with session.post(f"https://api.telegram.org/bot{token}/{method}", data=form,
            timeout=aiohttp.ClientTimeout(total=30)) as r:
            result = await r.json()
            return result if result.get("ok") else None
    except: return None

async def _try_colored(token, method, payload, is_form=False, file_field=None, file_path=None):
    """Try colored API call. Fix unquoted href for Bot API compatibility."""
    p1 = dict(payload)
    text_key = "caption" if "caption" in p1 else "text" if "text" in p1 else None
    if text_key and text_key in p1:
        p1[text_key] = _fix_html(p1[text_key])
        p1["parse_mode"] = "HTML"
    res = await (_api_form(token, method, p1, file_field, file_path) if is_form else _api_json(token, method, p1))
    if res: return res
    # Retry with original payload
    p2 = dict(payload)
    res = await (_api_form(token, method, p2, file_field, file_path) if is_form else _api_json(token, method, p2))
    if res: return res
    _log.debug(f"Colored API failed for {method}, falling back to Pyrogram")
    return None

async def _fetch_message(client, chat_id, msg_id):
    """Fetch proper Pyrogram Message object after Bot API send."""
    try:
        msg = await client.get_messages(chat_id, msg_id)
        if msg and not getattr(msg, 'empty', False):
            return msg
    except: pass
    return None

# ================================================================

class Bot(Client):
    def __init__(self):
        super().__init__(name="Bot", api_hash=API_HASH, api_id=APP_ID,
            plugins={"root": "plugins"}, workers=TG_BOT_WORKERS, bot_token=TG_BOT_TOKEN)
        self.LOGGER = LOGGER

    # ============================================================
    # 🎨 COLORED BUTTON OVERRIDES v13.2
    # Send colored via Bot API → fetch Message → return proper type
    # ============================================================

    async def send_message(self, chat_id, text, reply_markup=None, parse_mode=None, **kw):
        kb = _colored_kb(reply_markup) if reply_markup else None
        if kb:
            payload = {"chat_id": chat_id, "text": text, "reply_markup": kb}
            pm = _pm(parse_mode)
            if pm: payload["parse_mode"] = pm
            if kw.get("reply_to_message_id"):
                payload["reply_parameters"] = {"message_id": kw["reply_to_message_id"]}
            if kw.get("disable_web_page_preview"):
                payload["link_preview_options"] = {"is_disabled": True}
            res = await _try_colored(TG_BOT_TOKEN, "sendMessage", payload)
            if res:
                mid = res.get("result", {}).get("message_id")
                if mid:
                    msg = await _fetch_message(self, chat_id, mid)
                    if msg: return msg
        return await super().send_message(chat_id, text, reply_markup=reply_markup, parse_mode=parse_mode, **kw)

    async def send_photo(self, chat_id, photo, caption=None, reply_markup=None, parse_mode=None, **kw):
        kb = _colored_kb(reply_markup) if reply_markup else None
        if kb:
            photo_str = str(photo)
            is_local = os.path.exists(photo_str)
            if is_local:
                fields = {"chat_id": str(chat_id), "reply_markup": kb}
                if caption: fields["caption"] = caption
                pm = _pm(parse_mode)
                if pm: fields["parse_mode"] = pm
                res = await _try_colored(TG_BOT_TOKEN, "sendPhoto", fields, is_form=True, file_field="photo", file_path=photo_str)
            else:
                payload = {"chat_id": chat_id, "photo": photo_str, "reply_markup": kb}
                if caption: payload["caption"] = caption
                pm = _pm(parse_mode)
                if pm: payload["parse_mode"] = pm
                if kw.get("reply_to_message_id"):
                    payload["reply_parameters"] = {"message_id": kw["reply_to_message_id"]}
                res = await _try_colored(TG_BOT_TOKEN, "sendPhoto", payload)
            if res:
                mid = res.get("result", {}).get("message_id")
                if mid:
                    msg = await _fetch_message(self, chat_id, mid)
                    if msg: return msg
        return await super().send_photo(chat_id, photo, caption=caption, reply_markup=reply_markup, parse_mode=parse_mode, **kw)

    async def edit_message_text(self, chat_id, message_id, text, reply_markup=None, parse_mode=None, **kw):
        kb = _colored_kb(reply_markup) if reply_markup else None
        if kb:
            pm = _pm(parse_mode)
            payload = {"chat_id": chat_id, "message_id": message_id, "text": text, "reply_markup": kb}
            if pm: payload["parse_mode"] = pm
            res = await _try_colored(TG_BOT_TOKEN, "editMessageText", payload)
            if res: return res
            payload_cap = {"chat_id": chat_id, "message_id": message_id, "caption": text, "reply_markup": kb}
            if pm: payload_cap["parse_mode"] = pm
            res = await _try_colored(TG_BOT_TOKEN, "editMessageCaption", payload_cap)
            if res: return res
        return await super().edit_message_text(chat_id, message_id, text, reply_markup=reply_markup, parse_mode=parse_mode, **kw)

    async def edit_message_caption(self, chat_id, message_id, caption, reply_markup=None, parse_mode=None, **kw):
        kb = _colored_kb(reply_markup) if reply_markup else None
        if kb:
            pm = _pm(parse_mode)
            payload_cap = {"chat_id": chat_id, "message_id": message_id, "reply_markup": kb}
            if caption: payload_cap["caption"] = caption
            if pm: payload_cap["parse_mode"] = pm
            res = await _try_colored(TG_BOT_TOKEN, "editMessageCaption", payload_cap)
            if res: return res
            if caption:
                payload_text = {"chat_id": chat_id, "message_id": message_id, "text": caption, "reply_markup": kb}
                if pm: payload_text["parse_mode"] = pm
                res = await _try_colored(TG_BOT_TOKEN, "editMessageText", payload_text)
                if res: return res
        return await super().edit_message_caption(chat_id, message_id, caption, reply_markup=reply_markup, parse_mode=parse_mode, **kw)

    async def edit_message_reply_markup(self, chat_id, message_id, reply_markup=None, **kw):
        kb = _colored_kb(reply_markup) if reply_markup else None
        if kb:
            res = await _api_json(TG_BOT_TOKEN, "editMessageReplyMarkup",
                {"chat_id": chat_id, "message_id": message_id, "reply_markup": kb})
            if res: return res
        return await super().edit_message_reply_markup(chat_id, message_id, reply_markup=reply_markup, **kw)

    # ============================================================

    async def start(self, *args, **kwargs):
        await super().start(*args, **kwargs)
        usr_bot_me = await self.get_me()
        self.uptime = datetime.now()

        self.start_invitelinks = {}
        for idx, channel_id in enumerate(FSUB_START_CHANNELS):
            try:
                link = (await self.get_chat(channel_id)).invite_link
                if not link:
                    await self.export_chat_invite_link(channel_id)
                    link = (await self.get_chat(channel_id)).invite_link
                self.start_invitelinks[channel_id] = link
            except Exception as e:
                self.LOGGER(__name__).warning(e)
                self.LOGGER(__name__).warning(f"Bot can't Export Invite link from FSUB_START_{idx+1}! Value: {channel_id}")
                self.LOGGER(__name__).info("\nBot Stopped. Join https://t.me/WarungRim for support")
                sys.exit()

        self.link_invitelinks = {}
        for idx, channel_id in enumerate(FSUB_LINK_CHANNELS):
            if channel_id in self.start_invitelinks:
                self.link_invitelinks[channel_id] = self.start_invitelinks[channel_id]
                continue
            try:
                link = (await self.get_chat(channel_id)).invite_link
                if not link:
                    await self.export_chat_invite_link(channel_id)
                    link = (await self.get_chat(channel_id)).invite_link
                self.link_invitelinks[channel_id] = link
            except Exception as e:
                self.LOGGER(__name__).warning(e)
                self.LOGGER(__name__).warning(f"Bot can't Export Invite link from FSUB_LINK_{idx+1}! Value: {channel_id}")
                self.LOGGER(__name__).info("\nBot Stopped. Join https://t.me/WarungRim for support")
                sys.exit()

        try:
            db_channel = await self.get_chat(CHANNEL_ID)
            self.db_channel = db_channel
            test = await self.send_message(chat_id=db_channel.id, text="Test Message")
            await test.delete()
        except Exception as e:
            self.LOGGER(__name__).warning(e)
            self.LOGGER(__name__).warning(f"Make Sure bot is Admin in DB Channel, Current Value {CHANNEL_ID}")
            self.LOGGER(__name__).info("\nBot Stopped. Join https://t.me/WarungRim for support")
            sys.exit()

        self.set_parse_mode(ParseMode.HTML)
        self.LOGGER(__name__).info(f"Bot Running..!\n\nCreated by https://t.me/RimZoHun")
        self.LOGGER(__name__).info(f"FSUB START: {len(FSUB_START_CHANNELS)} channel(s) active")
        self.LOGGER(__name__).info(f"FSUB LINK: {len(FSUB_LINK_CHANNELS)} channel(s) active")
        self.LOGGER(__name__).info("🎨 Colored buttons engine v13.2 active!")
        self.username = usr_bot_me.username

        app = web.AppRunner(await web_server())
        await app.setup()
        await web.TCPSite(app, "0.0.0.0", PORT).start()

    async def stop(self, *args):
        global _aio_session
        if _aio_session and not _aio_session.closed:
            await _aio_session.close()
            _aio_session = None
        await super().stop()
        self.LOGGER(__name__).info("Bot stopped.")
