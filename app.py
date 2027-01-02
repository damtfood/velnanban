"""வேல் நண்பன் - desktop trading companion. Indication மட்டும்; order எதுவும் போடாது."""
import boot
if __name__ == "__main__":
    boot.start()          # கனமான import-களுக்கு முன்: உடனே "திறக்கிறது" காட்டு
import hashlib, json, os, re, secrets, sys, tempfile, threading, time, datetime as dt
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import engine as E
import brain as B
import kite as K
import analysis as A
import startup as S
import lock as L
import ai
import keys
import preopen
import forecast
import fast
import petwin
import license_store
import mktlab
import pro
import extras
import daily
import options
import outlook
import backtest

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
PORT, TOKEN = 8756, secrets.token_hex(16)
VOICE = "ta-IN-ValluvarNeural"
VOICES = {
    ("ta", "male"): "ta-IN-ValluvarNeural",
    ("ta", "female"): "ta-IN-PallaviNeural",
    ("en", "male"): "en-IN-PrabhatNeural",
    ("en", "female"): "en-IN-NeerjaNeural",
}
MIME = {
    ".mp3": "audio/mpeg", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".webp": "image/webp", ".svg": "image/svg+xml", ".ico": "image/x-icon",
    ".css": "text/css; charset=utf-8", ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8", ".woff2": "font/woff2",
}
AUDIO = Path(tempfile.gettempdir()) / "vel_voice"
AUDIO.mkdir(exist_ok=True)


TONE = {"happy": ("+8%", "+8Hz"), "alert": ("+7%", "+4Hz"), "angry": ("+5%", "-3Hz"),
        "sad": ("-6%", "-5Hz"), "love": ("-1%", "+4Hz"), "calm": ("+0%", "+1Hz")}
SAY = {"RSI": "ஆர் எஸ் ஐ", "EMA": "இ எம் ஏ", "VWAP": "விவேப்", "SL": "ஸ்டாப் லாஸ்", "50 MA": "ஐம்பது எம் ஏ",
       "RR": "ரிஸ்க் ரிவார்டு", "CE": "கால்", "PE": "புட்", "HH/HL": "ஹையர் ஹை ஹையர் லோ",
       "Support": "சப்போர்ட்", "support": "சப்போர்ட்", "resistance": "ரெசிஸ்டன்ஸ்", "Resistance": "ரெசிஸ்டன்ஸ்",
       "pre-open": "ப்ரீ ஓப்பன்", "candle": "கேண்டில்", "CALL": "கால்", "PUT": "புட்",
       "Entry": "என்ட்ரி", "Supertrend": "சூப்பர் டிரெண்ட்", "Breakout": "பிரேக் அவுட்",
       "Scalp": "ஸ்கால்ப்", "pattern": "பேட்டர்ன்", "pts": "பாயிண்ட்ஸ்", "Bullish": "புல்லிஷ்", "Bearish": "பியரிஷ்"}


def english_only(text):
    """English mode: ஒரே செய்தியில் இரண்டு மொழி வரக்கூடாது."""
    text = B.english(text)
    parts = re.split(r"(?<=[.!?])\s+", text)
    keep = [p for p in parts if not re.search("[\u0b80-\u0bff]", p)]
    if len(keep) < len(parts):
        keep.append("There is a new update. Please check the screen.")
    return " ".join(keep)


def personal(text, name):
    """பெயர் இருந்தால் அதைச் சொல்; இல்லையேல் விளிச்சொல்லே வேண்டாம் (நீ/வா/போ)."""
    call = r"(?<![\w\u0b80-\u0bff])(?:டேய்|மச்சான்|மச்சா|[Mm]achan|[Mm]acha|[Dd]ei)(?![\w\u0b80-\u0bff])"
    if name and name not in ("டேய்", "dei"):
        text = re.sub(call, lambda _: name, text)
        return re.sub(rf"({re.escape(name)})([\s,!]+{re.escape(name)})+", r"\1", text)
    text = re.sub(call + r"[,]?[ \t]*", "", text)
    return re.sub(r"[ \t]+([!?.,])", r"\1", text).strip(" ,")


def speakable(text):
    """குரலுக்கு: HTML/emoji/punctuation நீக்கி, natural உச்சரிப்பில்."""
    text = re.sub(r"<[^>]+>", " ", text)
    # பெரிய எண்கள் சரளமாக: 82,184.81 -> 82184
    text = re.sub(r"(\d{1,3}(?:,\d{2,3})+|\d{4,})(\.\d+)?", lambda m: m[1].replace(",", ""), text)
    text = re.sub(r"\b1:(\d)\b", r"1 to \1", text)
    for a, b in (("SL", "stop loss"), ("CE", "call"), ("PE", "put"), ("RR", "risk reward")):
        text = re.sub(rf"\b{a}\b", b, text)
    text = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]", "", text)
    is_tamil = any("\u0b80" <= ch <= "\u0bff" for ch in text)
    rupees, percent = ("ரூபாய் ", " சதவீதம்") if is_tamil else ("rupees ", " percent")
    text = text.replace("·", ", ").replace("|", ", ").replace("->", " ").replace("₹", rupees)
    text = text.replace("%", percent)
    if is_tamil:
        for a, b in SAY.items():
            text = re.sub(rf"\b{re.escape(a)}\b", b, text)
    return " ".join(text.split())


class Core:
    def __init__(self, demo=False):
        self.demo = B.Demo() if demo else None
        self.cfg = S.load()
        self.name, self.mode, self.front = self.cfg["name"], "run", "main"
        K.enabled = self.cfg["source"] == "kite"
        self.set_mode(None if not demo else "old")
        mktlab.LANG = self.cfg.get("lang", "ta")
        mktlab.FVG_ON = self.cfg.get("fvg_smc", True)
        self.tf_trend = {}
        self.locked = bool(self.cfg["lock"])
        self.tts, self.tts_lock = {}, threading.Lock()
        self.bars, self.fast, self.box = {}, {}, {}
        self.selected, self.talk = self.cfg.get("selected"), False
        for label in self.cfg["stocks"]:
            self.track(label)
        self.lock, self.speaking = threading.Lock(), threading.Lock()
        self.mic, self.hush = threading.Lock(), threading.Event()
        self.done, self.heard, self.said = set(), set(), {}
        self.day, self.closed, self.exited = None, {}, set()
        self.msg = dict(id=0, mood="love", text=personal(f"வெற்றி வேல் {self.name}! வந்துட்டியா, நான் ரெடிடா.", self.name), audio=None)
        self.indexes, self._tamil_indexes, self._en_indexes, self.updated, self.error = [], [], [], "", ""
        self._ver = 1
        self.notify = lambda title, text: None
        self.answering = False
        self.pet_visible = lambda: False
        self.queue, self.background = [], False
        self.qlock = threading.RLock()
        self.pending, self.mood, self.asking, self.recent = [], "calm", False, {}
        self.quiet_since = time.time()
        self.ear = ""
        self.announce = None
        self.journal, self.trend15 = None if demo else pro.Journal(K.DIR), {}
        self.daily = None if demo else daily.Daily(K.DIR)
        if not demo:          # event day என்றால் முதல் scan-லிருந்தே தடை
            E.BLOCK.update({d: dt.time(0, 0) for d in self.cfg.get("events", [])})
        self.sources = {}                       # ticker -> data எங்கிருந்து வந்தது
        self.feed = {}                          # ticker -> பின்னணியில் எடுத்த புதிய data
        self.license_at = 0
        self.check_license()

    def check_license(self):
        """7 நாள் free trial; பிறகு Store subscription. ஒரு மணி நேரத்துக்கு ஒருமுறை சரிபார்."""
        if time.time() - self.license_at < 3600:
            return
        self.license_at = time.time()
        self.licensed, self.license_note = license_store.require_subscription_or_trial(
            S.trial_days_used(self.cfg))
        if self.demo:
            self.licensed, self.license_note = True, ""

    def connect(self):
        """திறந்ததும் Gemini, Angel தானாக connect; net இல்லையென்றால் மறுபடி முயற்சி."""
        for wait in (0, 10, 30, 60):
            time.sleep(wait)
            ai.verify()
            try:
                if k := K.N.keys(K.DIR):
                    K.N.login(k)
            except Exception:
                pass
            if ai.state != "net / பதில் பிரச்சனை":
                break
        with self.lock:
            self._ver += 1

    def now(self):
        return self.demo.now() if self.demo else dt.datetime.now(E.IST)

    def _pick_voice(self, text):
        is_ta = any("\u0b80" <= ch <= "\u0bff" for ch in text)
        gender = self.cfg.get("voice_gender", "male")
        if gender not in ("male", "female"):
            gender = "male"
        return VOICES[("ta" if is_ta else "en", gender)]

    def voice(self, text):
        text = speakable(text)
        rate, pitch = TONE.get(self.mood, ("+0%", "+0Hz"))
        vname = self._pick_voice(text)
        path = AUDIO / (hashlib.sha1((vname + rate + pitch + text).encode()).hexdigest() + ".mp3")
        if not path.exists():
            with self.tts_lock:
                if len(self.tts) > 250:
                    for old_k in list(self.tts.keys())[:100]:
                        self.tts.pop(old_k, None)
                self.tts[path.name] = (text, vname, rate, pitch)      # browser கேட்கும்போது உருவாகும்
        return "/audio/" + path.name

    def _trim_audio_cache(self, max_files=140):
        try:
            files = sorted(AUDIO.glob("*.mp3"), key=lambda p: p.stat().st_mtime)
            for old in files[:-max_files]:
                old.unlink(missing_ok=True)
        except OSError:
            pass

    def stream_voice(self, name, start, write):
        """audio துண்டு வந்தவுடன் அனுப்பு; முழுதும் வந்தால் atomic-ஆ சேமி."""
        import edge_tts
        with self.tts_lock:
            entry = self.tts.get(name)
        if not entry:
            return False
        text, vname, rate, pitch = entry
        data = bytearray()
        try:
            for chunk in edge_tts.Communicate(text, vname, rate=rate, pitch=pitch,
                                              connect_timeout=5, receive_timeout=10).stream_sync():
                if chunk["type"] == "audio":
                    if not data:
                        start()
                    data.extend(chunk["data"])
                    write(chunk["data"])
            if data:
                tmp = AUDIO / (name + ".tmp")
                tmp.write_bytes(data)
                os.replace(tmp, AUDIO / name)
                self._trim_audio_cache()
        except Exception:
            pass                                            # UI தன் சொந்த குரலை பயன்படுத்தும்
        return bool(data)

    def say(self, mood, text, urgent=False):
        if urgent and not getattr(self, "licensed", True) and not text.startswith("⏰"):
            return                                  # trial முடிந்தது: signal அறிவிப்பு இல்லை
        with self.qlock:
            self.queue.append((mood, text, urgent))

    def flush(self):
        with self.speaking:
            self._flush()

    def _flush(self):
        """ஒரு சுற்றில் வந்த எல்லா பேச்சையும் ஒரே செய்தியாக சொல்."""
        if not self.queue:
            return
        with self.qlock:
            if any(q[2] for q in self.queue):     # அவசரம் இருந்தால் சும்மா பேச்சு மட்டும் நீக்கு; alert, பதில் எதுவும் தொலையாது
                idle = {t.format(name=self.name) for _, t in B.IDLE_TALK}
                self.queue = [q for q in self.queue if q[1] not in idle]
            self.queue = list({q[1]: q for q in self.queue}.values())
            ordered = sorted(self.queue, key=lambda q: not q[2])     # அவசரம் முதலில்
            items, self.queue = ordered[:3], ordered[3:]
        if not items:
            return
        urgent = any(u for *_, u in items)
        mood = next((m for m, _, u in items if u), items[0][0])
        text = B.casual(mood, " ".join(t for _, t, _ in items))
        english = self.cfg.get("lang") == "en"
        other = self.cfg.get("name_en") or ""
        text = personal(text, other if english else self.name)
        text = english_only(ai.translate(text)) if english else B.tamil(text)
        self.quiet_since = time.time()
        muted = time.time() < self.cfg.get("mute_until", 0) and not (self.asking or self.answering)
        self.answering = False
        if muted and not urgent:
            return                                  # focus mode: முக்கியமானது மட்டும்
        if urgent and B.idle_seconds() > 180:
            mood, text = "angry", ("Hey, where are you? Come quickly! " if english else f"டேய் {self.name}! எங்கடா போன? சீக்கிரம் வா! ") + text
        self.mood = mood
        audio = None if muted else self.voice(text)
        with self.lock:
            self.msg = dict(id=self.msg["id"] + 1, mood=mood, text=text, audio=audio, ask=self.asking, muted=muted)
            self._ver += 1
            self.asking = False
        # pet திரையில் இருந்தால் Windows box வேண்டாம்: அது pet-ஐ மறைக்கும்
        if (urgent or self.front == "pet") and not muted and not self.pet_visible():
            self.notify(f"{B.FACE[mood]} வேல் நண்பன்", text[:250])

    def fresh(self, key, now):
        last = self.recent.get(key)
        if last and (now - last).total_seconds() < 180:
            return False
        self.recent[key] = now
        return True

    def ask(self, text):
        self.asking = True
        with self.qlock:
            self.queue.insert(0, ("love", B.tamil(text), True))

    def step(self):
        now, out, errors = self.now(), [], []
        speak = self.mode == "run"
        if self.selected not in self.symbols():
            self.selected = None
        if self.day != now.date():          # புது நாள்: பழைய நினைவுகளை அழி
            self.day = now.date()
            for store in (self.heard, self.said, self.closed, self.exited, self.recent, self.pending):
                store.clear()
        if speak and (c := B.clock_line(now, self.name, self.done)):
            self.say(*c)
        if f"{now:%H:%M}" >= "09:15":
            self.pending.clear()
        market = now.weekday() < 5 and "09:00" <= f"{now:%H:%M}" <= "15:31"
        if speak and now.weekday() < 5 and "09:12" <= f"{now:%H:%M}" < "09:15":
            if self.demo or not preopen.available():      # broker இருந்தால் விலை கேட்க வேண்டாம்
                self.auto_premarket(now)
        new_bars = {}
        for label, ticker in self.symbols().items():
            speak = self.mode == "run" and self.selected in (None, label)     # தேர்ந்த symbol மட்டும் பேசு
            try:
                raw = self.demo.fetch(label, now) if self.demo else self.live(ticker)
                closed_5m = E.to_5min(raw, now) if len(raw) else None
                b = E.indicators(closed_5m) if (closed_5m is not None and len(closed_5m)) else None
                log, replay_out = [], None
                if b is not None and len(b) >= 60:
                    replay_out = E.replay(b, now.date(), log)
                s = E.state(label, raw, now, b=b, replay_out=replay_out)
                item = dict(name=label, kind=s["kind"], title=s["title"], text=s["text"], price=num(s["price"]),
                            levels=[num(x) for x in s["levels"]] if s["levels"] else None, note=s["note"],
                            lines=s["lines"], candles=[], change=None, trades=0, wins=0, losses=0, signals=[])
                before = raw[raw.index.date < raw.index[-1].date()] if len(raw) else raw   # கடைசி data நாளுக்கு முந்தைய close
                if len(before) and s["price"] is not None:
                    prev_c = float(before.Close.iloc[-1])
                    if prev_c > 0:
                        item["change"] = num((s["price"] / prev_c - 1) * 100)
                if b is not None and len(b):
                    if replay_out is None:
                        replay_out = E.replay(b, now.date(), log)
                    pos, _, last, trades, losses = replay_out
                    item["signals"] = log[-8:]
                    try:       # சின்ன box-ல் பிழை வந்தாலும் மீதி app ஓடணும்
                        if len(b) >= 60 and now.weekday() < 5 and "09:30" <= f"{now:%H:%M}" < "15:30":
                            if card := E.trade_card(b, raw, now):
                                src = "" if self.demo else self.sources.get(ticker, "")
                                if (now - raw.index[-1]).total_seconds() > 300 or self.lag(ticker) > 15:
                                    card["warn"] = "Data பழையது! Broker app-ல் விலை பாரு."
                                elif "தாமதம்" in src:
                                    card["warn"] = "Angel விலை தாமதம்! Broker app-ல் விலை பாரு."
                                elif src.startswith("Yahoo"):
                                    card["warn"] = "Delay data (Yahoo). இதை வைத்து entry எடுக்காதே."
                                item["trade"] = card
                    except Exception as ex:
                        errors.append(f"{label} trade box: {ex}")
                    try:
                        item["pro"] = self.pro(label, item, b, raw, now)
                    except Exception as ex:
                        errors.append(f"{label} pro: {ex}")
                    item["chance"] = E.chance_status(b, now) if len(b) >= 60 else "Chart data போதவில்லை (60 candle வேணும்)."
                    item["adv"] = adv = A.advice(b, now.date())
                    if s["title"] != "Data பழையது" and (more := outlook.read(b, now.date())):
                        item["lines"] = item["lines"] + [("wait", more)]
                        if adv:
                            item["adv"] = adv = dict(adv, extra=more)
                    if speak and market and adv and abs(adv["score"]) >= 5 and s["title"] != "Data பழையது" \
                            and self.said.get((label, "bias")) != adv["bias"] \
                            and self.fresh((label, adv["bias"]), now):
                        self.said[(label, "bias")] = adv["bias"]
                        self.say("alert", f"{E.NAMES[label]}: {adv['bias']}.")
                    wins = max(0, int(trades - losses - bool(pos)))
                    item.update(trades=trades, losses=int(losses), wins=wins)
                    last60 = b.iloc[-60:]
                    cols = [last60[c].tolist() for c in ("Open", "High", "Low", "Close", "ma50", "st", "sar")]
                    item["candles"] = [[f"{t:%H:%M}", *map(num, v)] for t, *v in zip(last60.index, *cols)]
                    cur = raw[(raw.index >= last60.index[-1] + dt.timedelta(minutes=E.TF)) & (raw.index <= now)]
                    if len(cur) and cur.index[0].date() == last60.index[-1].date():      # நடப்பு candle: chart live-ஆக அசையும்
                        item["candles"] = item["candles"][1:] + [[f"{cur.index[0].floor('5min'):%H:%M}",
                            num(cur.Open.iloc[0]), num(cur.High.max()), num(cur.Low.min()), num(cur.Close.iloc[-1]),
                            *item["candles"][-1][5:]]]
                    try:
                        self.timeframe(label, ticker, item, raw, now)
                    except Exception as ex:
                        errors.append(f"{label} chart: {ex}")
                if len(raw):
                    item["note"] += (" · " if item["note"] else "") + f"கடைசி data {raw.index[-1]:%d/%m %H:%M}"
                if not self.demo:
                    preopen.apply(label, ticker, raw, now, item)
                if closed_5m is not None:
                    new_bars[label] = (ticker, closed_5m, item)
                item["forecast"], call = forecast.update(label, raw, now, closed=closed_5m)
                if speak and call:
                    self.say("alert", call)
                out.append(item)
                if speak and market:
                    if o := B.opening_line(now, label, raw, self.done):
                        self.say(*o)
                    spoken = B.line(s, self.name)
                    hit = s["title"] in ("இலக்கு எட்டியது", "ஸ்டாப் லாஸ் அடித்தது")
                    closed = item["trades"] - int(item["trades"] - item["wins"] - item["losses"] > 0)
                    seen = self.closed.get(label)
                    self.closed[label] = closed
                    # app நடுவில் திறந்தால் பழைய exit-ஐ சொல்லாதே
                    if seen is not None and closed > seen and (label, closed) not in self.exited:
                        self.exited.add((label, closed))
                        self.say(*B.exit_line(label, last, self.name))
                    key = (s["title"], s["levels"] and round(s["levels"][0]))
                    if hit:
                        if (label, item["trades"]) not in self.exited:
                            self.exited.add((label, item["trades"]))
                            self.say(*spoken)
                    elif spoken and self.said.get(label) != key and self.fresh((label, key), now):
                        self.said[label] = key
                        self.say(*spoken)
                    if item["losses"] >= E.MAX_LOSSES and (label, "limit") not in self.heard:
                        self.heard.add((label, "limit"))
                        self.say("angry", f"டேய் {self.name}! {E.NAMES[label]}-ல இன்னைக்கு {item['losses']} ஸ்டாப் லாஸ். "
                                          "இனி ட்ரேட் எடுக்காம இருக்கறது நல்லது.", True)
                    for k, text in s["psay"]:
                        if (label, k) not in self.heard:
                            self.heard.add((label, k))
                            self.say("alert", "மச்சா, " + text)
            except Exception as ex:
                errors.append(f"{label}: {ex}")
                # ஒரு தடவை data தவறினால் chart-ஐ அழிக்காதே: கடைசி card-ஐ "பழையது" என்று காட்டு
                if old := next((i for i in self.indexes if i["name"] == label), None):
                    stale = old.get("trade") and dict(old["trade"], warn="Data வரவில்லை! Broker app-ல் விலை பாரு.")
                    out.append(dict(old, kind="wait", title="Data பழையது", text="டிரேட் எடுக்க வேண்டாம்.",
                                    levels=None, adv=None, trade=stale))
        out = [i for i in out if i["name"] in self.symbols()]
        self.check_license()
        if not self.licensed:                       # chart, விலை தெரியும்; signal மட்டும் பூட்டு
            out = [dict(i, kind="wait", title="Trial முடிஞ்சது", text=self.license_note,
                        trade=None, levels=None, adv=None, pro=None) for i in out]
        tamil_out = B.tamil(out)
        en_out = B.english(out)
        speak = self.mode == "run"
        if speak and self.announce and (i := next((x for x in out if x["name"] == self.announce), None)) \
                and i.get("price") is not None:
            self.announce = None
            self.say("alert", self.summary(i), True)
        if speak and not self.demo and (c := preopen.alert(now, self.done, self.selected)):
            self.say(*c)
        # மேலே காட்டுவது தேர்ந்த symbol-ன் source; கடைசியாக வந்த stock-ன் source அல்ல
        source = self.sources.get(self.symbols().get(self.selected or "NIFTY 50"), "data வரவில்லை")
        with self.lock:
            self.bars = {**self.bars, **new_bars}
            self.indexes, self._tamil_indexes, self._en_indexes = out, tamil_out, en_out
            self.updated = f"{now:%H:%M:%S} · {'demo' if self.demo else source}"
            self.error = "; ".join(errors)[:200]
            self._ver += 1
        if not self.demo:
            backtest.keep(new_bars)
        if speak and market and not self.queue and time.time() - self.quiet_since > 1200:
            mood, text = B.random.choice(B.IDLE_TALK)
            self.say(mood, text.format(name=self.name))
            self.quiet_since = time.time()
        if not self.background:
            self.flush()
        elif self.queue and not self.speaking.locked():   # குரல் உருவாக்கம் analysis-ஐ நிறுத்தக் கூடாது
            threading.Thread(target=self.flush, daemon=True).start()

    def chat(self, text):
        self.answering = True                    # பயனர் கேட்டது: பதில் கண்டிப்பாக பேச வேண்டும்
        found = re.search(r"\d{4,6}(\.\d+)?", text.replace(",", ""))
        low, high = (10000, 50000) if self.pending[:1] == ["NIFTY 50"] else (50000, 150000)
        if self.pending and found and low <= float(found[0]) <= high:
            label = self.pending[0]
            try:
                self.premarket(label, float(found[0]), flush=False)
                self.pending.pop(0)
                if self.pending:
                    self.ask(f"{E.NAMES[self.pending[0]]} விலை என்ன?")
            except Exception:
                self.ask("விலை எடுக்க முடியலடா. இன்னொரு தடவை சொல்லு.")
            self.flush()
            return
        named = [i for i in self.indexes if i["name"].split()[0].lower() in text.lower() or E.NAMES.get(i["name"], "") in text]
        about = named[0]["name"] if named else self.selected or (self.indexes[0]["name"] if self.indexes else "")
        lang = self.cfg.get("lang", "ta")
        is_news_q = any(B.found(w, text.lower()) for w in mktlab.NEWS_WORDS)
        short = len(text.split()) <= 10
        guide = next((i.get("pro") for i in self.indexes if i["name"] == about), None)
        if guide and any(w in text.lower() for w in ("trend", "candle", "guide", "status", "என்ன பண்ண", "enna panna", "போக்கு", "நிலை")):
            now_candle = guide.get("candle")
            if lang == "en":
                reply = f"{about}: 5 min {pro.EN[guide['t5']]}, 15 min {pro.EN[guide['t15']]}. " + \
                    (f"Current candle: {now_candle['en']}. " if now_candle else "") + guide["en"]
            else:
                reply = f"{E.NAMES.get(about, about)}: 5 நிமிடம் {pro.TA[guide['t5']][:-2]}, 15 நிமிடம் {pro.TA[guide['t15']][:-2]}. " + \
                    (f"இப்போ candle: {now_candle['ta']}. " if now_candle else "") + guide["ta"]
            self.say("alert", reply)
            self.flush()
            return
        local = (mktlab.spoken(text, about, lang=lang) or B.data_reply(text.lower(), self.indexes)) if (short or is_news_q) else None
        if local:                       # விலை / SL / target / news: AI-க்கு காத்திருக்காமல் உடனே, app data-வில் இருந்து
            self.say("alert", local)
            self.flush()
            return
        focus = named or [i for i in self.indexes if i["name"] == self.selected] or self.indexes
        mood, reply = ai.chat(text, self.name, focus, B.chat(text, self.name, focus), dict(
            lang=lang, selected=self.selected,
            time=f"{self.now():%d/%m %A %H:%M}", mode=self.mode, data_source="kite" if K.enabled else "yahoo (delay)",
            updated=self.updated, error=self.error, stocks=list(self.cfg["stocks"]), demo=bool(self.demo),
            autorun_app=self.cfg["autorun_app"], autorun_pet=self.cfg["autorun_pet"], last_message=self.msg["text"],
            analysis=mktlab.fresh(about), news=mktlab.news_context(about), guide=guide))
        self.say(mood, reply)
        self.flush()

    def live(self, ticker):
        if not self.background:
            raw, self.sources[ticker] = K.fetch(ticker)
            return raw
        if ticker not in self.feed:
            self.feed[ticker] = dict(raw=None, src="", at=time.monotonic(), error="data எடுக்கிறேன்...")
            threading.Thread(target=self.pull, args=(ticker,), daemon=True).start()
        f = self.feed[ticker]
        if f["raw"] is None:
            raise RuntimeError(f["error"])
        self.sources[ticker] = f["src"] + (f" · {age:.0f}s பழைய data" if (age := self.lag(ticker)) > 15 else "")
        return f["raw"]

    def lag(self, ticker):
        f = self.feed.get(ticker)
        return time.monotonic() - f["at"] if f else 0

    def pull(self, ticker):
        """ஒரு symbol-க்கு ஒரு thread: server மெதுவானாலும் app நிற்காது."""
        while ticker in self.symbols().values():
            try:
                raw, src = K.fetch(ticker)
                self.feed[ticker] = dict(raw=raw, src=src, at=time.monotonic(), error="")
            except Exception as ex:
                self.feed[ticker]["error"] = str(ex)[:80]
                time.sleep(3)
            time.sleep(1)
        self.feed.pop(ticker, None)

    def backup_speech(self, audio, lang_code, first):
        """Google fail ஆனால் Gemini; அதுவும் fail ஆனால் காரணத்தை 10 நிமிடத்துக்கு ஒருமுறை சொல்."""
        if time.time() < getattr(self, "backup_wait", 0):
            return ""
        try:
            return ai.transcribe(audio.get_wav_data(), lang_code)
        except Exception as ex:
            self.backup_wait = time.time() + 60
            if time.time() - getattr(self, "mic_warned", 0) > 600:
                self.mic_warned = time.time()
                code = getattr(ex, "code", None)
                why = ("Gemini free limit தீர்ந்தது" if code == 429 else "Gemini key சரியில்லை" if code in (400, 401, 403)
                       else "Gemini key போடவில்லை" if "key" in str(ex) else "Google, Gemini இரண்டும் பதில் தரவில்லை")
                self.say("sad", f"குரலை எழுத்தாக்க முடியல. {why}. Type பண்ணு.", True)
                self.flush()
            return ""

    def listen(self):
        """பேசி முடிக்கும் வரை அமைதியாக கேள். 1.2 வினாடி அமைதி = முடிந்தது."""
        if not self.mic.acquire(blocking=False):
            return ""
        try:
            import numpy as np, sounddevice as sd, speech_recognition as sr
            self.hush.clear()
            self.ear = "listen"
            start_id, chunks, noise, speaking, quiet = self.msg["id"], [], [], False, 0
            with sd.InputStream(samplerate=16000, channels=1, dtype="int16", blocksize=1600) as mic:
                for n in range(200):                      # அதிகபட்சம் 20 வினாடி
                    if self.hush.is_set() or self.msg["id"] != start_id:
                        return ""                         # நிறுத்தினால் / alert வந்தால்
                    data = mic.read(1600)[0].copy()
                    level = float(np.abs(data.astype(np.int32)).mean())
                    chunks.append(data)
                    if n < 4:
                        noise.append(level)
                        continue
                    floor = float(np.median(noise))
                    if not speaking and level < floor * 1.8:
                        noise.append(level)
                        if len(noise) > 20:
                            noise.pop(0)
                    loud = level > max(230, min(floor * 2.8, 1400))   # adaptive noise floor
                    if loud:
                        speaking, quiet = True, 0
                    elif speaking:
                        quiet += 1
                        if quiet >= 7:
                            break
                    else:
                        chunks = chunks[-5:]
                        if n >= 90:
                            return ""
            if not speaking:
                return ""
            self.ear = "think"
            try:
                audio = sr.AudioData(np.concatenate(chunks).tobytes(), 16000, 2)
                rec = sr.Recognizer()
                rec.operation_timeout = 8          # Google பதில் தராவிட்டால் மாட்டிக்கொள்ளாதே
                lang_code = "en-IN" if self.cfg.get("lang") == "en" else "ta-IN"
                try:
                    text = rec.recognize_google(audio, language=lang_code)
                except sr.UnknownValueError:
                    # Smart fallback: if user spoke English while in Tamil mode (or vice-versa)
                    alt = "ta-IN" if lang_code == "en-IN" else "en-IN"
                    text = rec.recognize_google(audio, language=alt)
            except sr.UnknownValueError:
                self.answering = True
                self.say("calm", "சரியா கேக்கல, இன்னொரு தடவை சொல்லு.")
                self.flush()
                return ""
            except (sr.RequestError, TimeoutError, OSError) as ex:
                text = self.backup_speech(audio, lang_code, ex)
                if not text:
                    return ""
            if self.hush.is_set():
                return ""
            self.chat(text)
            return text
        finally:
            self.ear = ""
            self.mic.release()

    def source_choice(self, name):
        K.enabled = name == "kite"
        self.setting("source", name)
        if not K.enabled or K.client:
            return ""
        url = K.start()
        if url:
            import webbrowser
            webbrowser.open(url)
            return "Browser-ல் Kite login பண்ணு."
        return "" if K.client else "Kite key இல்லை. இப்போதைக்கு Yahoo (free)."

    def prefs(self, d):
        if "talking" in d:
            self.talk = time.time() + 20 if d["talking"] else 0
        if d.get("selected") in self.symbols():
            if d["selected"] != self.selected:
                self.announce = d["selected"]          # தேர்ந்ததும் நிலை சொல்
            self.selected = d["selected"]
            self.setting("selected", self.selected)
        if isinstance(d.get("capital"), int):
            self.setting("capital", max(0, min(1_000_000_000, d["capital"])))
        if isinstance(d.get("max_loss"), int):
            self.setting("max_loss", max(0, min(10_000_000, d["max_loss"])))
        if isinstance(d.get("lot"), int) and self.selected:
            self.setting("lot", {**self.cfg.get("lot", {}), self.selected: max(0, min(100_000, d["lot"]))})
        if isinstance(d.get("vix_max"), int):
            self.setting("vix_max", max(0, min(100, d["vix_max"])))
        if isinstance(d.get("events"), str):
            found = sorted({x for x in d["events"].replace(" ", "").split(",") if len(x) == 10 and x[4] == x[7] == "-"})
            self.setting("events", found[:60])
        if d.get("tf") in extras.FRAMES:
            self.setting("tf", d["tf"])
        if isinstance(d.get("name"), str):
            self.name = d["name"].strip()[:30] or "டேய்"
            self.setting("name", self.name)
        if isinstance(d.get("name_en"), str):
            self.setting("name_en", d["name_en"].strip()[:30])
        if isinstance(d.get("night"), bool):
            self.setting("night", d["night"])
        if d.get("signal_mode") in E.MODES:
            self.setting("signal_mode", d["signal_mode"])
            self.set_mode(d["signal_mode"])
        if "strict" in d:
            self.setting("signal_mode", "strict" if d["strict"] else "old")
            self.set_mode()
        if "fvg_smc" in d:
            self.setting("fvg_smc", bool(d["fvg_smc"]))
            mktlab.FVG_ON = bool(d["fvg_smc"])
        if "simple" in d:
            self.setting("simple", bool(d["simple"]))
        if d.get("lang") in ("ta", "en"):
            mktlab.LANG = d["lang"]
            mktlab.cache.pop(("news", self.selected), None)
            self.setting("lang", d["lang"])
        if d.get("voice_gender") in ("male", "female"):
            self.setting("voice_gender", d["voice_gender"])
        if isinstance(d.get("volume"), int):
            self.setting("volume", max(0, min(100, d["volume"])))
        if "mute" in d:
            self.setting("mute", bool(d["mute"]))
        with self.lock:
            self._ver += 1

    def vix(self):
        if not self.demo and (k := K.N.keys(K.DIR)):
            K.N.TOKENS[pro.VIX] = ("NSE", "99926017")
            K.feed.watch(k, K.DIR, pro.VIX)
            return K.feed.quote(pro.VIX)

    def max_loss(self):
        """சொந்த limit; இல்லையென்றால் capital-ல் 2% (PDF risk rule)."""
        return self.cfg.get("max_loss", 0) or int(self.cfg.get("capital", 0) * 0.02)

    def block(self, vix, now):
        """Event day (நாள் முழுவதும்) அல்லது VIX limit தாண்டினால் (அந்த நேரத்திலிருந்து) புது trade இல்லை."""
        if self.demo:
            return ""
        today, limit = f"{now:%Y-%m-%d}", self.cfg.get("vix_max", 22)
        if not limit and E.BLOCK.get(today) != dt.time(0, 0):
            E.BLOCK.pop(today, None)
        if today in self.cfg.get("events", []):
            E.BLOCK[today] = dt.time(0, 0)
            return "Event day (RBI / Budget)"
        if limit and vix and vix > limit and "09:15" <= f"{now:%H:%M}" < "15:30":
            E.BLOCK.setdefault(today, now.time())
        if today in E.BLOCK and E.BLOCK[today] != dt.time(0, 0):
            return f"VIX {limit}-ஐ தாண்டியது"
        E.BLOCK.pop(today, None)
        return ""

    def set_mode(self, name=None):
        name = name or self.cfg.get("signal_mode") or ("strict" if self.cfg.get("strict", True) else "old")
        E.STRICT_ATR, E.STRICT_MAX = E.MODES[name]
        E.STRICT, self.signal_mode = name != "old", name

    def timeframe(self, label, ticker, item, raw, now):
        """தேர்ந்த timeframe chart; அந்த candle-ன் trend மாறினால் தகவல் alert."""
        tf = self.cfg.get("tf", 5)
        item["tf"] = tf
        if tf == 5:
            return
        df = extras.bars(raw, now, tf, ticker)
        if df is None or not len(df):
            item["candles"] = []
            return
        item["candles"] = extras.candles(df, tf, lambda v: round(float(v), 2))
        closed = df.Close.iloc[:-1]
        side, key = pro.trend(closed), (label, tf)
        before, self.tf_trend[key] = self.tf_trend.get(key), side
        if before and before != side and side != "SIDE" and label == self.selected and self.mode == "run":
            name = "1 நாள்" if tf == 1440 else f"{tf} நிமிட"
            self.say("alert", f"{E.NAMES.get(label, label)} {name} போக்கு {pro.TA[side][:-2]}. தகவல் மட்டும், trade signal அல்ல.")

    def pro(self, label, item, b, raw, now):
        vix = self.vix()
        item["blocked"] = self.block(vix, now)
        out = pro.analyse(item, b, raw, now, vix, self.max_loss(), self.cfg.get("lot", {}).get(label, 0))
        if not out:
            return None
        before, self.trend15[label] = self.trend15.get(label), out["t15"]
        if (before and before != out["t15"] and out["t15"] != "SIDE" and label == self.selected
                and self.mode == "run" and "09:30" <= f"{now:%H:%M}" < "15:30"):
            self.say("alert", f"{E.NAMES.get(label, label)} 15 நிமிட போக்கு {pro.TA[out['t15']][:-2]} பக்கம் மாறியது.")
        if self.journal:
            self.journal.record(label, item.get("trade"), out, now)
            self.journal.candle(label, b, vix)
            out["journal"] = self.journal.summary()
        out["lot"], out["max_loss"] = self.cfg.get("lot", {}).get(label, 0), self.cfg.get("max_loss", 0)
        out["capital"] = self.cfg.get("capital", 0)
        out["events"], out["vix_max"], out["blocked"] = self.cfg.get("events", []), self.cfg.get("vix_max", 22), item["blocked"]
        if not self.demo and (k := K.N.keys(K.DIR)):
            chain = options.get(k, K.DIR, label, item.get("price"))
            out["chain"] = chain
            card, levels = item.get("trade"), item.get("levels")
            if card and card["state"] == "ENTRY":
                out["strike"] = options.helper(chain, card["side"], card["entry"], card["sl"], card["target"])
            elif out.get("spread") and levels:
                out["strike"] = options.helper(chain, 1 if item["kind"] == "call" else -1, *levels)
        if self.daily:
            today = f"{now:%Y-%m-%d}"
            out["score"] = dict(today=self.daily.score(label, today), all=self.daily.score(label))
        return out

    def summary(self, i):
        text = f"{E.NAMES.get(i['name'], i['name'])} விலை {i['price']:.2f}"
        if i.get("change") is not None:
            text += f", {abs(i['change']):.2f} சதவீதம் {'ஏற்றம்' if i['change'] >= 0 else 'இறக்கம்'}"
        if i["title"] == "Data பழையது":
            return text + ". Data பழையது, டிரேட் வேண்டாம்."
        if adv := i.get("adv"):
            text += f". {adv['bias']}. Support {adv.get('support') or 'இல்லை'}, resistance {adv.get('resist') or 'இல்லை'}"
        if p := i.get("pro"):
            text += f". 15 நிமிட போக்கு {pro.TA[p['t15']][:-2]}. {p['ta']}"
            return text
        return text + f". {i['title']}."

    def analyse_loop(self):
        """எல்லா symbol-க்கும் analysis-ஐ முன்னாடியே தயார் செய்; தேர்ந்ததும் உடனே தெரியும்."""
        while True:
            time.sleep(2)
            for label in list(self.bars):
                try:
                    result = mktlab.analyse(self, label)
                    if self.daily:
                        price = next((i.get("price") for i in self.indexes if i["name"] == label), None)
                        self.daily.record(label, result, price, self.now())
                except Exception:
                    pass
            time.sleep(8)

    def status_box(self, now, label, why=""):
        """Signal box இல்லாத நேரத்திலும் நிலை காட்டு (9:00 முதல், சந்தை முடிந்த பிறகும்)."""
        t = f"{now:%H:%M}"
        phase = ("MARKET HOLIDAY" if now.weekday() > 4 else "EARLY" if t < "09:00" else
                 "PRE-OPEN" if t < "09:15" else "LIVE STATUS" if t < "15:30" else "MARKET CLOSED")
        item = next((i for i in self.indexes if i["name"] == label), None)
        if not item or item.get("price") is None:
            return dict(box=phase, color="grey", check=f"{label}: data எடுக்கிறேன்... {self.error}".strip())
        change = f" ({item['change']:+.2f}%)" if item.get("change") is not None else ""
        lines = [f"{label} {item['price']:,.2f}{change}", f"{item['title']}: {item['text']}"]
        if adv := item.get("adv"):
            lines.append(f"{adv['bias']} · Score {adv['score']:+d}/7 · RSI {adv['rsi']}")
            lines.append(f"Support {adv.get('support') or '-'} · Resist {adv.get('resist') or '-'}")
        if why:
            lines.append(why)
        lines.append(f"{now:%H:%M:%S} · {item.get('note', '')}")
        return dict(box=phase, color="grey", check="\n".join(lines))

    def fast_loop(self):
        """தேர்ந்த index-ஐ விநாடிக்கு ஒரு முறை பார்த்து பெரிய box தயாரி."""
        while True:
            time.sleep(1)
            try:
                now, label = self.now(), self.selected or "NIFTY 50"
                if self.demo:
                    self.box = {}
                    continue
                if label not in self.bars or now.weekday() > 4 or not "09:15" <= f"{now:%H:%M}" < "15:30":
                    self.box = self.status_box(now, label)
                    continue
                ticker, bars, item = self.bars[label]
                if label not in self.fast:
                    self.fast[label] = fast.Fast(K.DIR / f"scalp-{label.replace(' ', '')}.json")
                signal = {"call": 1, "put": -1}.get(item.get("kind"), 0) if "எடுக்கலாம்" in item.get("title", "") else 0
                src, f = self.sources.get(ticker, ""), self.feed.get(ticker)
                live = f and f["raw"] is not None and self.lag(ticker) < 4 and \
                    (src == "Kite" or src.startswith("Angel One"))
                price = float(f["raw"].Close.iloc[-1]) if live else None
                if E.STRICT:               # 1 விநாடி scalp signal strict mode-ல் இல்லை
                    self.box = {}
                    continue
                box, say = self.fast[label].update(price, now, bars, signal)
                if price is None:          # live feed இல்லை: BUY/SELL காட்டாதே, ஆனால் நிலை சொல்
                    self.box = self.status_box(now, label, "1 விநாடி live feed இல்லை: scalp signal நிறுத்தம்")
                    continue
                if not self.licensed:
                    self.box = self.status_box(now, label, self.license_note)
                    continue
                self.box = dict(box, name=label, stats=self.fast[label].stats())
                if say and self.mode == "run" and not self.locked:
                    self.say("alert", f"{E.NAMES[label]}. {say}", True)
                    threading.Thread(target=self.flush, daemon=True).start()     # scalping நிற்கக் கூடாது
            except Exception as ex:
                self.box = self.status_box(self.now(), self.selected or "NIFTY 50", str(ex)[:60])

    def symbols(self):
        return {**E.SYMBOLS, **self.cfg["stocks"]}

    def track(self, label):
        E.NAMES[label] = label
        if self.demo and label not in self.demo.data:
            d = self.demo.data["NIFTY 50"] / 10
            self.demo.data[label] = d

    def add_stock(self, text, exchange="NSE"):
        label = text.strip().upper()
        if not re.fullmatch(r"[A-Z0-9&-]{1,20}", label) or exchange not in ("NSE", "BSE"):
            return "Stock symbol சரியில்லை. உதாரணம்: RELIANCE, TCS"
        if label in self.symbols():
            return "ஏற்கனவே இருக்கு."
        if len(self.cfg["stocks"]) >= 8:
            return "அதிகபட்சம் 8 stock தான்."
        ticker = label + (".NS" if exchange == "NSE" else ".BO")
        if not self.demo:
            try:
                if k := K.N.keys(K.DIR):
                    K.feed._folder = K.DIR
                    K.feed.token(k, ticker)
                else:
                    E.fetch(ticker)
            except LookupError as ex:
                return f"{ex}. Spelling / NSE-BSE பாரு."
            except Exception as ex:
                return f"{label} சேர்க்க முடியல. காரணம்: {str(ex)[:120] or type(ex).__name__}"
        self.track(label)
        self.setting("stocks", {**self.cfg["stocks"], label: ticker})
        return ""

    def remove_stock(self, label):
        if label not in self.cfg["stocks"]:
            return "இதை நீக்க முடியாது."
        ticker = self.cfg["stocks"][label]
        self.setting("stocks", {k: v for k, v in self.cfg["stocks"].items() if k != label})
        K.feed.forget(ticker)
        self.closed.pop(label, None)
        if not self.demo:
            mktlab.forget(label)
            backtest._kept.pop(label, None)
        with self.lock:
            self.indexes = [i for i in self.indexes if i["name"] != label]
            self._tamil_indexes = [i for i in self._tamil_indexes if i["name"] != label]
            self._en_indexes = [i for i in self._en_indexes if i["name"] != label]
            self.bars.pop(label, None)
            self._ver += 1
        return ""

    def unlock(self, password):
        if self.cfg["lock"] and L.check(self.cfg["lock"], password):
            self.locked = False
        return dict(ok=not self.locked)

    def set_password(self, password, old=""):
        """புதிது / மாற்றம். ஏற்கனவே lock இருந்தால் பழைய password வேண்டும்."""
        if self.cfg["lock"] and not L.check(self.cfg["lock"], old):
            return dict(note="பழைய password தவறு.")
        try:
            data, code = L.create(password)
        except ValueError as ex:
            return dict(note=str(ex))
        self.setting("lock", data)
        return dict(note="", code=code)

    def remove_password(self, old):
        if not self.cfg["lock"] or not L.check(self.cfg["lock"], old):
            return dict(note="பழைய password தவறு.")
        self.setting("lock", None)
        self.locked = False
        return dict(note="AppLock எடுத்தாச்சு.")

    def reset_password(self, code, password):
        if not self.cfg["lock"] or not L.check_code(self.cfg["lock"], code):
            return dict(note="Recovery code தவறு.")
        try:
            data, new = L.create(password)
        except ValueError as ex:
            return dict(note=str(ex))
        self.setting("lock", data)
        return dict(note="", code=new)      # UI code காட்டிய பிறகு புதிய password-ஆல் திறக்கும்

    def setting(self, key, value):
        self.cfg[key] = value
        S.save(self.cfg)

    def autorun(self, key, on):
        """key: app | pet. Windows registry மாற்ற முடியாவிட்டால் பழைய நிலையே."""
        old = self.cfg["autorun_" + key]
        self.cfg["autorun_" + key] = bool(on)
        try:
            S.apply(self.cfg)
        except OSError:
            self.cfg["autorun_" + key] = old
            return "Windows auto run மாற்ற முடியலடா."
        S.save(self.cfg)
        return "" if sys.platform == "win32" else "Auto run Windows-ல் மட்டும்."

    def auto_premarket(self, now):
        """Kite இருந்தால் 9:12 pre-open விலையை தானே எடு; type செய்ய வேண்டாம்."""
        if self.demo or not (K.client and K.enabled):
            if (now.date(), "ask") not in self.done:
                self.done.add((now.date(), "ask"))
                self.pending[:] = list(E.SYMBOLS)
                self.ask(f"ஒரு சந்தேகம் {self.name}. {E.NAMES[self.pending[0]]} ப்ரீ ஓப்பன் விலை என்ன? சொல்லு.")
            return
        for label, ticker in E.SYMBOLS.items():
            if (now.date(), "pre", label) not in self.done:
                try:
                    self.premarket(label, K.ltp(ticker), flush=False)
                    self.done.add((now.date(), "pre", label))
                except Exception:
                    pass

    def loop(self):
        self.background = True
        while True:
            began = time.monotonic()
            if self.mode != "stop":
                try:
                    self.step()
                except Exception as ex:
                    self.error = str(ex)[:200]
            time.sleep(max(0.1, 1 - (time.monotonic() - began)))

    def snapshot(self):
        with self.lock:
            lang = self.cfg.get("lang", "ta")
            ai_state = B.english(ai.state) if (lang == "en" and ai.state) else ai.state
            s = dict(ver=self._ver, box=self.box, volume=self.cfg.get("volume", 90), mute=self.cfg.get("mute", False),
                     lang=lang, voice_gender=self.cfg.get("voice_gender", "male"), fvg_smc=mktlab.FVG_ON,
                     strict=E.STRICT, signal_mode=self.signal_mode, tf=self.cfg.get("tf", 5), night=self.cfg.get("night", False), name_en=self.cfg.get("name_en", ""), simple=self.cfg.get("simple", True),
                     selected=self.selected, user="" if self.name == "டேய்" else self.name, mode=self.mode, front=self.front, demo=bool(self.demo),
                     msg=B.english(self.msg) if lang == "en" else self.msg, ear=self.ear,
                     indexes=self._en_indexes if lang == "en" else self._tamil_indexes,
                     updated=self.updated, error=self.error,
                     source="kite" if K.enabled else "yahoo", stocks=list(self.cfg["stocks"]),
                     autorun=dict(app=self.cfg["autorun_app"], pet=self.cfg["autorun_pet"]),
                     locked=self.locked, haslock=bool(self.cfg["lock"]),
                     ai=f"{ai.VERSION} · AI: " + (ai_state or ("ready" if ai.key() else ("no key" if lang == "en" else "key இல்லை"))))
        if s["locked"]:             # pet-க்கு பேச்சு மட்டும்
            s.update(indexes=[], stocks=[], error="")
        return s

    def premarket(self, label, price, flush=True):
        raw = self.demo.fetch(label, self.now()) if self.demo else self.live(E.SYMBOLS[label])
        prev = raw[raw.index.date < self.now().date()].Close.iloc[-1]
        gap = (price / prev - 1) * 100
        self.say("alert", f"{E.NAMES[label]} பாத்துட்டேன்டா. {E.bias(gap)[1]}.")
        if flush:
            self.flush()
        return dict(gap=round(float(gap), 2), bias=E.bias(gap)[1])


def num(x):
    return None if x is None or x != x else round(float(x), 2)


def saved_window(w):
    """முதல் முறை / screen-க்கு வெளியே என்றால் maximized."""
    import webview
    try:
        if w and any(s.x - 50 <= w["x"] < s.x + s.width - 100 and s.y - 10 <= w["y"] < s.y + s.height - 100
                     for s in webview.screens):
            return dict(width=w["width"], height=w["height"], x=w["x"], y=w["y"], maximized=w["max"])
    except Exception:
        pass
    return dict(maximized=True)


def remember_window(core, win):
    state = dict(core.cfg.get("window") or dict(width=1366, height=760, x=40, y=40, max=True))

    def resized(width, height):
        if not state["max"] and width > 400:
            state.update(width=int(width), height=int(height))

    def moved(x, y):
        if not state["max"] and x > -10000:
            state.update(x=int(x), y=int(y))

    win.events.resized += resized
    win.events.moved += moved
    win.events.maximized += lambda: state.update(max=True)
    win.events.restored += lambda: state.update(max=False)
    win.events.closing += lambda: core.setting("window", dict(state))


def serve(core, port=PORT):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body, kind="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def local(self):
            return self.headers.get("Host", "").split(":")[0] == "127.0.0.1"

        def do_GET(self):
            if not self.local():
                return self.send(403, b"{}")
            path = self.path.split("?")[0]
            if path == "/kite":
                try:
                    from urllib.parse import parse_qs, urlsplit
                    K.login(parse_qs(urlsplit(self.path).query)["request_token"][0])
                    msg = "Kite login ஆச்சு. இந்த tab-ஐ மூடலாம்."
                except Exception:
                    msg = "Kite login ஆகலை. App-ஐ மறுபடி திற."
                return self.send(200, msg.encode(), "text/plain; charset=utf-8")
            if path == "/api/wake":          # இரண்டாவது முறை திறந்தால் window-ஐ காட்டு
                core.show()
                return self.send(200, b"{}")
            if path == "/api/state":
                return self.send(200, json.dumps(core.snapshot()).encode())
            if path in ("/", "/pet"):
                page = (ROOT / "ui" / ("pet.html" if path == "/pet" else "index.html")).read_text(encoding="utf-8")
                if path == "/":
                    page = page.replace("</body>", keys.PANEL + "</body>") if "</body>" in page else page + keys.PANEL
                return self.send(200, page.replace("__TOKEN__", TOKEN).encode(), "text/html; charset=utf-8")
            base = {"/audio/": AUDIO, "/assets/": ROOT / "ui" / "assets"}
            for prefix, folder in base.items():
                f = folder / Path(path).name
                if path.startswith(prefix) and f.is_file():
                    kind = MIME.get(f.suffix.lower(), "application/octet-stream")
                    return self.send(200, f.read_bytes(), kind)
            name = path.removeprefix("/audio/")
            with core.tts_lock:
                known = name in core.tts
            if path.startswith("/audio/") and known:
                def start():
                    self.send_response(200)
                    self.send_header("Content-Type", "audio/mpeg")
                    self.send_header("Connection", "close")
                    self.end_headers()
                self.close_connection = True
                if core.stream_voice(name, start, self.wfile.write):
                    return
            self.send(404, b"{}")

        def do_POST(self):
            if not self.local() or self.headers.get("X-Token") != TOKEN:
                return self.send(403, b"{}")
            try:
                length = min(max(int(self.headers.get("Content-Length", 0)), 0), 4000)
                raw_body = self.rfile.read(length) if length else b""
                d = json.loads(raw_body) if raw_body else {}
                p = self.path
                reply = lambda x: self.send(200, json.dumps(x).encode())
                if p == "/api/unlock":
                    return reply(core.unlock(str(d["password"])[:64]))
                if p == "/api/password/reset":
                    return reply(core.reset_password(str(d["code"])[:40], str(d["password"])[:65]))
                if p == "/api/show":
                    core.show()
                    return self.send(200, b"{}")
                if core.locked:
                    return self.send(423, b"{}")
                if p == "/api/fullscreen":
                    getattr(core, "fullscreen", lambda: None)()
                    return self.send(200, b"{}")
                if p == "/api/lock":
                    core.locked = bool(core.cfg["lock"])
                    core.hush.set()
                    return self.send(200, b"{}")
                if p == "/api/password/set":
                    return reply(core.set_password(str(d["password"])[:65], str(d.get("old", ""))[:64]))
                if p == "/api/password/remove":
                    return reply(core.remove_password(str(d["old"])[:64]))
                if p == "/api/backtest":
                    return reply(backtest.run(core, str(d["symbol"])[:30], d.get("cost"), str(d.get("strategy", "app"))[:10]))
                if p == "/api/lab":
                    return reply(mktlab.analyse(core, str(d["symbol"])[:30]))
                if p == "/api/lab/ask":
                    return reply(dict(text=mktlab.ask(str(d["symbol"])[:30], str(d["text"]), lang=core.cfg.get("lang", "ta"))))
                if p == "/api/prefs":
                    core.prefs(d)
                    return reply({})
                if p == "/api/keys":
                    note, kind = "", d.get("kind")
                    if kind in keys.FIELDS:
                        note = keys.save(kind, d.get("values") or {})
                        if kind == "kite" and not note:
                            note = core.source_choice("kite")
                    return reply(dict(note=note, status=keys.status()))
                if p == "/api/stock/add":
                    return reply(dict(note=core.add_stock(str(d["symbol"])[:30], str(d["exchange"]))))
                if p == "/api/stock/remove":
                    return reply(dict(note=core.remove_stock(str(d["symbol"])[:30])))
                if self.path == "/api/mode" and d["mode"] in ("run", "pause", "stop"):
                    core.mode = d["mode"]
                    return self.send(200, b"{}")
                if self.path == "/api/autorun" and d["key"] in ("app", "pet") and isinstance(d["on"], bool):
                    return self.send(200, json.dumps(dict(note=core.autorun(d["key"], d["on"]))).encode())
                if self.path == "/api/premarket" and d["name"] in E.SYMBOLS and 0 < float(d["price"]) < 1e7:
                    return self.send(200, json.dumps(core.premarket(d["name"], float(d["price"]))).encode())
                if self.path == "/api/chat" and str(d["text"]).strip():
                    core.chat(str(d["text"])[:200])
                    return self.send(200, b"{}")
                if self.path == "/api/listen":
                    return self.send(200, json.dumps(dict(text=core.listen())).encode())
                if self.path == "/api/hush":
                    core.hush.set()
                    return self.send(200, b"{}")
                if self.path == "/api/source" and d["source"] in ("yahoo", "kite"):
                    return self.send(200, json.dumps(dict(note=core.source_choice(d["source"]))).encode())
                self.send(400, b"{}")
            except Exception:
                self.send(400, b"{}")

    core.show = getattr(core, "show", lambda: None)
    class Server(ThreadingHTTPServer):
        allow_reuse_address = sys.platform != "win32"    # Windows-ல் இரண்டு app ஒரே port பிடிக்காமல்

    server = Server(("127.0.0.1", port), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main():
    core = Core(demo="--demo" in sys.argv)
    single = sys.platform == "win32" and not core.demo     # boot.py mutex ஏற்கனவே ஒரே app-ஐ உறுதி செய்தது
    try:
        server = serve(core)
    except OSError:
        if not single:              # ஏற்கனவே ஓடுகிறது
            if "--startup" not in sys.argv:
                boot.wake(PORT)
            return
        server = serve(core, 0)     # port-ஐ வேறு program பிடித்திருக்கிறது: வேறு port-ல் திற
    port = server.server_port
    if single:
        boot.publish(port=port)
    threading.Thread(target=core.loop, daemon=True).start()
    if not core.demo:
        threading.Thread(target=core.connect, daemon=True).start()
        threading.Thread(target=core.analyse_loop, daemon=True).start()
    threading.Thread(target=core.fast_loop, daemon=True).start()
    if not core.demo and K.enabled and (login_url := K.start()):
        import webbrowser
        webbrowser.open(login_url)
    os.environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = "--autoplay-policy=no-user-gesture-required"
    import webview, pystray
    from PIL import Image
    url = f"http://127.0.0.1:{port}"
    show_main, show_pet = S.windows(core.cfg, "--startup" in sys.argv or S.booted_now())
    core.front = "main" if show_main else "pet"
    win = webview.create_window("வேல் நண்பன்", url, min_size=(900, 600), background_color="#0a0b0d",
                                hidden=not show_main, **{"width": 1280, "height": 780, **saved_window(core.cfg.get("window"))})
    remember_window(core, win)
    # இந்த window எப்போதும் மறைந்தே இருக்கும்: pet mode-ல் குரல் play பண்ண மட்டும். தெரியும் pet = petwin.py
    voice = webview.create_window("Voice", url + "/pet", width=220, height=270, hidden=True)
    pet = {}

    def no_taskbar():
        if sys.platform == "win32":
            voice.native.ShowInTaskbar = False

    voice.events.before_show += lambda: no_taskbar()

    def pet_visible(on):
        if "set" in pet:
            pet["set"](on)

    def hush():
        voice.evaluate_js("player && player.pause(); window.speechSynthesis && speechSynthesis.cancel()")

    def make_pet():
        if sys.platform == "win32":
            pet["set"] = petwin.create(core, show, hush)
            pet["set"](core.front == "pet")

    def minimized():
        core.front = "pet"
        pet_visible(True)

    def restored():
        if hidden.is_set():         # மறைந்த window-ன் maximize event pet-ஐ மறைக்கக் கூடாது
            return
        core.front = "main"
        pet_visible(False)

    win.events.maximized += restored
    quitting, hidden = threading.Event(), threading.Event()
    if not show_main:
        hidden.set()

    def show():
        if quitting.is_set():
            raise RuntimeError("மூடிக்கொண்டிருக்கிறது")
        hidden.clear()
        core.front = "main"
        pet_visible(False)
        win.show()
        if sys.platform == "win32":     # minimize ஆகியிருந்தால் மட்டும்; maximized அளவு அப்படியே இருக்கும்
            import ctypes
            hwnd = ctypes.c_void_p(win.native.Handle.ToInt64())
            if ctypes.windll.user32.IsIconic(hwnd):
                ctypes.windll.user32.ShowWindow(hwnd, 9)
            ctypes.windll.user32.SetForegroundWindow(hwnd)
        else:
            win.restore()

    def closing():
        if quitting.is_set():
            return True
        core.front = "pet"
        core.locked = bool(core.cfg["lock"])     # மூடினால் lock
        hidden.set()
        threading.Timer(0.1, lambda: hidden.is_set() and (win.hide(), pet_visible(True))).start()
        return False

    def quit_app(icon, _):
        if quitting.is_set():
            return
        quitting.set()
        watchdog = threading.Timer(5, os._exit, (0,))     # எதாவது சிக்கினாலும் process கண்டிப்பாக முடியும்
        watchdog.daemon = True
        watchdog.start()

        def close_server():
            server.shutdown()
            server.server_close()

        for step in (close_server, boot.release, icon.stop, lambda: pet_visible(False), voice.destroy, win.destroy):
            try:
                step()
            except Exception:
                pass                # ஒன்று தோற்றாலும் மீதியை மூடு

    def allow_shutdown(_, e):       # Windows shutdown / Task Manager-ஐ தடுக்காதே
        from System.Windows.Forms import CloseReason
        if e.CloseReason in (CloseReason.WindowsShutDown, CloseReason.TaskManagerClosing):
            e.Cancel = False

    def hook_shutdown():
        if sys.platform == "win32":
            win.native.FormClosing += allow_shutdown

    img = Image.open(ROOT / "ui" / "assets" / "icon.ico")
    tray = pystray.Icon("vel", img, "வேல் நண்பன்", pystray.Menu(
        pystray.MenuItem("திற", lambda *_: show(), default=True),
        pystray.MenuItem("முழுவதும் மூடு", quit_app)))
    core.show = show
    core.fullscreen = win.toggle_fullscreen
    core.quit = lambda: threading.Thread(target=quit_app, args=(tray, None), daemon=True).start()
    core.notify = lambda title, text: tray.notify(text, title) if tray.HAS_NOTIFICATION else None
    win.events.closing += closing
    win.events.before_show += lambda: make_pet()
    win.events.before_show += lambda: hook_shutdown()
    win.events.minimized += lambda: minimized()
    win.events.restored += lambda: restored()
    win.events.maximized += lambda: restored()      # maximized window திரும்ப வரும்போது
    tray.run_detached()
    boot.done()
    webview.start(lambda: boot.publish(ready=True) if single else None)
    boot.release()
    tray.stop()


def run():
    """எப்படி முடிந்தாலும் process மீதி இருக்கக் கூடாது; error வந்தால் தெரியப்படுத்து."""
    code = 0
    try:
        main()
    except Exception:
        import traceback
        code = 1
        boot.done()
        boot.release()
        try:
            boot.DIR.mkdir(parents=True, exist_ok=True)
            boot.LOG.write_text(traceback.format_exc(), encoding="utf-8")
        except OSError:
            pass
        boot.message(f"App திறக்க முடியல. விவரம்: {boot.LOG}")
    os._exit(code)


if __name__ == "__main__":
    run()
