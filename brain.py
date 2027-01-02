"""நண்பன் பேச்சு, emotion, demo data, idle detection."""
import ctypes, datetime as dt, re, sys
import numpy as np
import pandas as pd
import engine as E

FACE = {"love": "🥰", "happy": "😄", "alert": "🤩", "angry": "😠", "calm": "🙂", "sad": "🥺", "sleep": "😴"}


def idle_seconds():
    """Keyboard/mouse தொடாத நேரம் (Windows மட்டும்). Camera எதுவும் இல்லை."""
    if sys.platform != "win32":
        return 0
    class Info(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
    info = Info(ctypes.sizeof(Info), 0)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        return 0
    return ((ctypes.windll.kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000


def line(s, name):
    """engine நிலை -> (emotion, பேச்சு, அவசரமா). பேச வேண்டாம் என்றால் None."""
    who, t, lv = E.NAMES[s["name"]], s["title"], s["levels"]
    if "ரெடியா" in t or "எடுக்கலாம்" in t:
        return ("alert", s["say"], True)
    if "வரப்போகிறது" in t:
        side = "கால்" if s["kind"] == "call" else "புட்"
        where = "மேலே" if s["kind"] == "call" else "கீழே"
        return ("alert", f"{who} {side} தயார். {lv[0]:.0f} {where} போனால் எடு. ஸ்டாப் லாஸ் {lv[1]:.0f}, இலக்கு {lv[2]:.0f}.", True)
    if t == "இலக்கு எட்டியது":
        return ("happy", f"{who} இலக்கு எட்டியது. லாபத்தை எடுத்துக்கோ.", True)
    if t == "ஸ்டாப் லாஸ் அடித்தது":
        return ("sad", f"{who} ஸ்டாப் லாஸ் அடித்தது. வெளியே வா.", True)
    if "வாய்ப்பு வேண்டாம்" in t:
        return ("alert", f"{who} வாய்ப்பு வேண்டாம். எடுக்காதே.", True)
    if "இன்று போதும்" in t:
        return ("angry", f"டேய் {name}, போதும்டா! இன்னைக்கு லிமிட் முடிஞ்சிடுச்சு. இனிமே ட்ரேட் எடுக்காத.", True)
    if "தாண்டிவிட்டது" in t:
        return ("calm", f"{who} விலை ஓடிவிட்டது. துரத்தாதே.", False)
    if "ஓடுகிறது" in t:
        return ("calm", f"{who} ட்ரேட் ஓடுது. ஸ்டாப் லாஸ் {lv[1]:.0f} மறக்காத.", False)
    if "பழையது" in t:
        return ("sad", "டேய், data லேட்டா வருது. இப்போ ட்ரேட் எடுக்காத.", True)
    return None


def clock_line(now, name, done):
    """நேரப்படி நினைவூட்டல்கள். done = இன்று ஏற்கனவே சொன்னவை."""
    if now.weekday() > 4:
        return None
    for at, until, mood, text in (
        ("09:00", "09:10", "love", f"காலை வணக்கம்டா {name}! முருகன் துணை. சார்ட் பாக்க ரெடி ஆகு."),
        ("09:10", "09:15", "alert", f"டேய் {name}, வாடா! அஞ்சு நிமிஷத்துல மார்க்கெட் திறக்குது."),
        ("15:00", "15:15", "calm", "டேய், இனிமே புது ட்ரேட் வேண்டாம். இருக்கறத முடி."),
        ("15:15", "15:25", "alert", "மூணேகால் ஆச்சு. திறந்திருக்கிற position-ஐ இப்பவே close பண்ணு."),
        ("15:30", "16:00", "love", f"மார்க்கெட் முடிஞ்சது {name}. சாப்பிட்டு ரெஸ்ட் எடுடா."),
    ):
        if at <= f"{now:%H:%M}" < until and (now.date(), at) not in done:
            done.add((now.date(), at))
            return mood, text, at in ("09:00", "09:10", "15:15")
    return None


def opening_line(now, label, raw, done):
    """9:15 table rule: உண்மையான open வைத்து."""
    key = (now.date(), "open", label)
    if key in done or not "09:15" <= f"{now:%H:%M}" < "09:30":
        return None
    today, before = raw[raw.index.date == now.date()], raw[raw.index.date < now.date()]
    if today.empty or before.empty:
        return None
    done.add(key)
    gap = (today.Open.iloc[0] - before.Close.iloc[-1]) / before.Close.iloc[-1] * 100
    kind, words = E.bias(gap)
    mood = "calm" if kind == "wait" else "alert"
    return mood, f"{E.NAMES[label]} ஓப்பன் ஆச்சு. {words}. ஒன்பது முப்பது வரைக்கும் பாத்துட்டு இருடா.", True


class Demo:
    """மாதிரி data, வேகமான கடிகாரம். உண்மையான market அல்ல."""
    def __init__(self, speed=30):
        self.speed, self.t0 = speed, dt.datetime.now()
        self.data = {}
        for seed, (label, base) in enumerate((("NIFTY 50", 25400), ("SENSEX", 82800))):
            r, frames = np.random.default_rng(seed + 3), []
            for day in ("2026-01-05", "2026-01-06"):
                i = pd.date_range(f"{day} 09:15", periods=375, freq="1min", tz=E.IST)
                c = base + r.normal(0.15, base / 3200, 375).cumsum()
                o = np.r_[c[0], c[:-1]]
                frames.append(pd.DataFrame({"Open": o, "High": np.maximum(o, c) + r.random(375) * base / 6000,
                                            "Low": np.minimum(o, c) - r.random(375) * base / 6000, "Close": c}, index=i))
            self.data[label] = pd.concat(frames)

    def now(self):
        secs = (dt.datetime.now() - self.t0).total_seconds() * self.speed
        start = dt.datetime(2026, 1, 6, 9, 14, tzinfo=E.IST)
        return min(start + dt.timedelta(seconds=secs), start.replace(hour=15, minute=31))

    def fetch(self, label, now):
        d = self.data[label]
        return d[d.index <= now]


# ---- casual பேச்சு -------------------------------------------------------
import random

OPENERS = {
    "alert": ["", "மச்சா, கேளு. ", "டேய் டேய், இங்க பாரு. ", "ஏய், ரெடியா? "],
    "happy": ["", "செம்ம செம்ம! ", "அப்படி போடு! "],
    "sad": ["", "அட விடுடா. ", "கவலைப்படாத. "],
    "angry": ["", "சொன்னா கேளு. ", "எனக்கு கோவம் வருது. "],
    "calm": ["", "ஒண்ணும் அவசரம் இல்ல. ", "சும்மா சொல்றேன். "],
    "love": ["", "என் செல்லம். ", "முருகன் துணைடா. "],
}
IDLE_TALK = [
    ("love", "டேய் {name}, தண்ணி குடிச்சியா? கொஞ்சம் குடிச்சு chill ஆகுடா."),
    ("calm", "இப்போ clean setup இல்லடா. Wait பண்றதும் ஒரு super trade தான்!"),
    ("love", "கொஞ்சம் எழுந்து stretch பண்ணுடா. Signal வந்ததும் நானே வேல் தூக்கி கூப்பிடறேன்!"),
    ("calm", "Stop loss இல்லாம மட்டும் entry எடுக்காதடா, முருகன் மேல சத்தியம்!"),
    ("happy", "மச்சா, நிம்மதியா இரு! அவசரம் வேண்டாம், market எங்கேயும் ஓடிப் போகாது."),
    ("love", "வெற்றி வேல்! நல்ல chance வரும்போது cool ஆ பிடிக்கலாம் {name}."),
]


def casual(mood, text):
    return " ".join(re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]", "", text).split())          # முன்னாடி வெட்டி வார்த்தை சேர்க்காதே


WORDS = dict(sl=("stop loss", "stoploss", "sl ", "ஸ்டாப்"), entry=("entry", "என்ட்ரி", "நுழை"),
             target=("target", "டார்கெட்", "இலக்கு"), level=("support", "resistance", "level", "சப்போர்ட்", "ரெசிஸ்டன்ஸ்"),
             rsi=("rsi", "momentum"), price=("price", "vilai", "rate", "விலை", "evlo", "evalo", "எவ்வளவு", "எவ்ளோ"),
             trade=("trade", "trading", "buy", "sell", "vaanga", "vikka", "wait pann", "ட்ரேட்", "signal", "சிக்னல்", "call", "put", "கால்", "புட்", "edukkalama", "vaangalama"),
             all=("analysis", "அலசல்", "market", "மார்க்கெட்", "trend", "nifty", "நிஃப்டி", "sensex", "சென்செக்ஸ்", "eppadi", "epdi", "எப்படி"))


_WHOLE = {"sl", "call", "put", "rate", "red", "tea", "win", "hit", "gm", "gn", "fun", "yo", "vel", "all"}


def found(word, text):
    """ஆங்கில சொல் வார்த்தையின் தொடக்கத்தில் மட்டும் பொருந்தும் (irritate-ல் rate இல்லை). தமிழ்: எங்கு இருந்தாலும்."""
    word = word.strip()
    if not word.isascii():
        return word in text
    end = r"s?(?![a-z0-9])" if word in _WHOLE else ""
    return re.search(rf"(?<![a-z0-9]){re.escape(word)}{end}", text) is not None


MEANING = (   # "SL na enna" மாதிரி விளக்கக் கேள்விக்கு
    (("stop loss", "stoploss", "sl", "ஸ்டாப் லாஸ்"), "Stop loss-னா நஷ்டம் இதுக்கு மேல போகாம trade-ஐ விட்டு வெளியேற நீ முன்னாடியே வைக்கிற விலை."),
    (("target", "டார்கெட்", "இலக்கு"), "Target-னா லாபத்தை எடுத்துட்டு வெளியேற நீ முன்னாடியே வைக்கிற விலை."),
    (("entry", "என்ட்ரி"), "Entry-னா trade-க்குள்ள நுழையற விலை."),
    (("rsi",), "RSI-னா விலையோட வேகத்தை 0 முதல் 100 வரை காட்டுற அளவு. 70-க்கு மேல அதிகமா வாங்கியாச்சு, 30-க்கு கீழ அதிகமா வித்தாச்சு."),
    (("support", "சப்போர்ட்"), "Support-னா விலை கீழே வரும்போது நின்னு திரும்ப வாய்ப்புள்ள level."),
    (("resistance", "ரெசிஸ்டன்ஸ்"), "Resistance-னா விலை மேலே போகும்போது தடுக்க வாய்ப்புள்ள level."),
    (("call", "put", "கால்", "புட்"), "Call-னா விலை ஏறும்னு எதிர்பார்த்து வாங்கறது, Put-னா இறங்கும்னு எதிர்பார்த்து வாங்கறது."),
)
OTHER = ("bank nifty", "banknifty", "fin nifty", "finnifty", "midcap", "gold", "silver", "crude", "petrol", "diesel",
         "bitcoin", "crypto", "reliance", "tcs", "infosys", "hdfc", "sbi", "தங்கம்", "வெள்ளி", "பெட்ரோல்", "பேங்க் நிஃப்டி")
MARKET = ("market", "nifty", "sensex", "trend", "analysis", "மார்க்கெட்", "நிஃப்டி", "சென்செக்ஸ்", "அலசல்")
WHY = ("why", "yen", "ean", "reason", "kaaranam", "ஏன்", "காரணம்", "how to", "how do", "epdi podu", "eppadi podu", "எப்படி போட")
DEFINE = ("na enna", "naa enna", "na ena", "nna enna", "meaning", "artham", "what is a ", "what is an ", "explain", "என்றால்", "னா என்ன", "அர்த்தம்")


ALIAS = {"sbin": ("sbi",), "infy": ("infosys",), "hdfcbank": ("hdfc bank", "hdfc")}   # பேச்சில் சொல்லும் பெயர்


def stock_in(name, t):
    n = name.lower()
    return any(found(w, t) for w in (n, *ALIAS.get(n, ())))


def has_any(words, t):
    return any(found(w, t) for w in words)


def special(t, indexes):
    """விலை பட்டியல் பொருந்தாத கேள்விகள். (பதில், True) அல்லது (None, True = AI-க்கு விடு) அல்லது (None, False)."""
    if has_any(DEFINE, t):
        for words, meaning in MEANING:
            if has_any(words, t):
                return meaning, True
        return None, True
    if has_any(WHY, t):
        return None, True
    tracked = [i["name"].lower() for i in indexes]
    own = any(n not in ("nifty 50", "sensex") and stock_in(n, t) for n in tracked)      # user சேர்த்த stock
    if not own and (missing := [w for w in OTHER if found(w, t) and not any(n.startswith(w) for n in tracked)]):
        return f"{missing[0]} data app-ல இல்லடா. App-ல இருக்கறது: {', '.join(i['name'] for i in indexes) or 'data இன்னும் வரலை'}.", True
    if has_any(("nalaikku", "nalaiku", "naalaiku", "tomorrow", "next week", "நாளைக்கு"), t):
        return "நாளைக்கு எப்படி இருக்கும்னு என்னால உறுதியா சொல்ல முடியாதுடா. App இன்னைக்கு data-வை மட்டும் தான் பாக்குது.", True
    if has_any(("my", "en", "enoda", "ennoda", "என்", "என்னோட"), f" {t} ".replace(" என்ன", " ")) \
            and has_any(("profit", "loss", "balance", "லாபம்", "நஷ்டம்"), t) and has_any(("evlo", "evalo", "how much", "எவ்வளவு", "எவ்ளோ"), t):
        return "உன் account profit, loss app-க்கு தெரியாதுடா. Broker app-ல பாரு.", True
    return None, False


def data_reply(t, indexes):
    """கேட்டதை மட்டும், app-ல் உள்ள data-வில் இருந்து. Data கேள்வி இல்லை என்றால் None."""
    t = f" {t} "
    named = [i for i in indexes if stock_in(i["name"], t) or found(E.NAMES[i["name"]].lower(), t)
             or (i["name"] == "NIFTY 50" and found("nifty", t))]
    reply, handled = special(t, indexes)
    if handled:
        return reply
    asked = {k for k, words in WORDS.items() if any(found(w, t) for w in words)}
    market = named or has_any(MARKET, t)
    if not asked or (not market and re.search(r"எப்படி இருக்க(?!ு)|e?pp?adi iruka|epdi iruka", t)):
        return None
    if not market:      # "evlo", "eppadi", "rate" மட்டும் இருந்தால் market கேள்வி அல்ல
        topic = has_any(("price", "vilai", "விலை", "support", "resistance", "level", "rsi", "momentum", "sl", "stop loss",
                         "stoploss", "ஸ்டாப்", "entry", "என்ட்ரி", "target", "டார்கெட்", "இலக்கு", "trade", "ட்ரேட்", "signal",
                         "சிக்னல்", "call", "put", "buy", "sell", "vaanga", "vikka", "wait pann", "edukkalama", "vaangalama",
                         "சப்போர்ட்", "ரெசிஸ்டன்ஸ்", "நுழை", "கால்", "புட்"), t)
        if not topic or has_any(("call pannu", "call me", "phone", "போன்"), t):
            return None
    if not indexes:
        return "இன்னும் data வரலடா. கொஞ்சம் பொறு."
    out = []
    for i in named or indexes:
        if i["price"] is None:
            out.append(f"{E.NAMES[i['name']]}: data இல்லடா.")
            continue
        stale = i["title"] == "Data பழையது" or "இன்னும் வரவில்லை" in i.get("text", "")
        who = E.NAMES[i["name"]]
        part = [f"{who} {'கடைசி விலை' if stale or i['title'] == 'சந்தை மூடியுள்ளது' else 'இப்போ'} {i['price']:.0f}."]
        lv, adv = i.get("levels"), None if stale else i.get("adv")
        want = asked - {"all", "price"}
        if "trade" in want and has_any(("evlo", "evalo", "how many", "ethana", "ethanai", "எத்தனை", "எவ்ளோ"), t):
            out.append(f"{who}: இன்னைக்கு app signal படி {i.get('trades', 0)} trade, {i.get('wins', 0)} லாபம், {i.get('losses', 0)} stop loss.")
            continue
        closed = i["title"] == "சந்தை மூடியுள்ளது"      # அப்போது levels = pivot, support, resistance
        if stale and asked != {"price"}:
            part.append("Live data இல்ல, அதனால signal சொல்ல முடியாது.")
        elif asked != {"price"}:
            if not want or "trade" in want:
                part.append(f"{i['title']}.")
            if want & {"sl", "entry", "target", "trade"} or not want:
                if closed and want & {"sl", "entry", "target"}:
                    part.append("சந்தை மூடியிருக்கு, அதனால entry, stop loss, target இல்ல.")
                elif lv and not closed:
                    part.append(f"என்ட்ரி {lv[0]:.0f}, ஸ்டாப் லாஸ் {lv[1]:.0f}, டார்கெட் {lv[2]:.0f}.")
                elif want and not closed:
                    part.append("இப்போ trade setup இல்ல, அதனால entry, stop loss, target இல்ல.")
            if "rsi" in want:
                part.append(f"RSI {adv['rsi']}." if adv else "RSI கணக்கிட data போதல.")
            if "level" in want or not want:
                if closed and lv:
                    part.append(f"Pivot {lv[0]:.0f}, support {lv[1]:.0f}, resistance {lv[2]:.0f}.")
                elif adv:
                    part.append(f"Support {adv['support'] or 'இல்லை'}, resistance {adv['resist'] or 'இல்லை'}.")
                elif want:
                    part.append("Support resistance கணக்கிட data போதல.")
            if not want and adv:
                part.append(f"அலசல்: {adv['bias']}.")
                part.append(adv.get("extra", ""))
            if adv and has_any(("trend", "analysis", "அலசல்", "போக்கு"), t):
                part.append(adv.get("plan", ""))
        out.append(" ".join(part))
    return " ".join(out)


TAMIL = {
    "Three White Soldiers": "மூன்று வெள்ளை வீரர்கள்", "Three Black Crows": "மூன்று கருப்பு காகங்கள்", "Three": "மூன்று",
    "Dark Cloud Cover": "கருமேக அமைப்பு", "Piercing Line": "ஊடுருவும் கோடு", "Hanging Man": "தூக்கு மனிதன்", "Spinning Top": "பம்பரம்",
    "Marubozu": "முழு உடல்", "Harami": "ஹராமி", "Tweezer": "இடுக்கி", "Bull": "ஏற்ற", "Bear": "இறக்க", "Bottom": "அடி", "Top": "உச்சி",
    "Rising": "ஏறும்", "Falling": "இறங்கும்", "Wedge": "ஆப்பு அமைப்பு", "Triple": "மூன்று", "Inside": "உள்", "Outside": "வெளி",
    "Up": "மேல்", "Down": "கீழ்",
    "Inverted Head & Shoulders": "தலைகீழ் தலை தோள் அமைப்பு", "Head & Shoulders": "தலை தோள் அமைப்பு",
    "Morning Doji Star": "காலை டோஜி நட்சத்திரம்", "Evening Doji Star": "மாலை டோஜி நட்சத்திரம்", "Morning Star": "காலை நட்சத்திரம்",
    "Evening Star": "மாலை நட்சத்திரம்", "Shooting Star": "ஷூட்டிங் ஸ்டார்", "Bullish": "ஏற்ற", "Bearish": "இறக்க", "Engulfing": "விழுங்கும் அமைப்பு",
    "Dragonfly": "தும்பி", "Gravestone": "கல்லறை", "Inverted": "தலைகீழ்", "Hammer": "சுத்தியல்", "Doji": "டோஜி", "Double Bottom": "இரட்டை அடி",
    "Double Top": "இரட்டை உச்சி", "Ascending": "ஏறும்", "Descending": "இறங்கும்", "Symmetrical": "சமச்சீர்", "Triangle": "முக்கோணம்", "Flag": "கொடி",
    "Price Action": "விலை நகர்வு", "Heikin-Ashi": "ஹெய்கின் ஆஷி", "Supertrend": "சூப்பர் டிரெண்ட்", "Breakout": "உடைப்பு", "Scalp": "ஸ்கால்ப்",
    "pre-open": "சந்தை முன் விலை", "pullback": "திரும்பல்", "Pivot": "பிவட்", "candle": "கேண்டில்", "pattern": "அமைப்பு", "setup": "வாய்ப்பு",
    "signal": "சிக்னல்", "trade": "டிரேட்", "Entry": "நுழைவு", "CALL": "கால்", "PUT": "புட்", "stop loss": "ஸ்டாப் லாஸ்", "SL": "ஸ்டாப் லாஸ்",
    "target": "இலக்கு", "Support": "ஆதரவு", "Resistance": "தடை", "Trend": "போக்கு", "Momentum": "வேகம்", "Plan": "திட்டம்", "market": "சந்தை",
    "data": "தரவு", "chart": "வரைபடம்", "Gap": "இடைவெளி", "High": "உச்சம்", "Low": "தாழ்வு", "open": "திறப்பு", "close": "முடிவு",
    "RSI": "ஆர் எஸ் ஐ", "EMA": "இ எம் ஏ", "MA": "எம் ஏ", "SAR": "எஸ் ஏ ஆர்", "EXIT": "வெளியேறு", "app": "ஆப்", "Kite": "கைட்",
    "Angel": "ஏஞ்சல்", "AI": "ஏ ஐ", "key": "சாவி", "error": "பிழை", "net": "இணையம்", "limit": "வரம்பு", "NIFTY": "நிஃப்டி", "SENSEX": "சென்செக்ஸ்"}
_EN = re.compile(r"(?<![A-Za-z])(" + "|".join(map(re.escape, sorted(TAMIL, key=len, reverse=True))) + r")(?![A-Za-z])", re.I)
_LOW = {k.lower(): v for k, v in TAMIL.items()}


def tamil(x):
    """பேச்சிலும் screen-லும் வரும் ஆங்கில சொற்களை தமிழாக்கும். Stock பெயர், உன் பெயர் அப்படியே."""
    if isinstance(x, str):
        return _EN.sub(lambda m: _LOW[m[1].lower()], x)
    if isinstance(x, dict):
        return {k: v if k in ("name", "kind", "state", "result", "pro") else tamil(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [tamil(v) for v in x]
    return x


ENGLISH_PHRASES = (
    ("15 நிமிட போக்கு ஏற்றம்", "15-min trend UP"),
    ("15 நிமிட போக்கு இறக்கம்", "15-min trend DOWN"),
    ("5 நிமிடத்தோடு ஒத்துப்போகிறது", "agrees with 5-min"),
    ("5 நிமிடத்துக்கு எதிராக உள்ளது, கவனம்", "against 5-min, caution"),
    ("அசைவு குறைவு, பக்கவாட்டில் நகர வாய்ப்பு", "Low movement, may go sideways"),
    ("அசைவு அதிகம், கவனம்", "High movement, caution"),
    ("அசைவு சாதாரணம்", "Normal movement"),
    ("விலை இன்றைய உச்சத்துக்கு அருகில்", "Price near today's high"),
    ("விலை இன்றைய தாழ்வுக்கு அருகில்", "Price near today's low"),
    ("விலை இன்றைய range நடுவில்", "Price mid-range today"),
    ("சந்தை மூடியுள்ளது", "Market Closed"),
    ("காத்திருங்கள்", "WAIT"),
    ("இன்னும் சிக்னல் இல்லை.", "No active signal yet."),
    ("இன்றைய data இன்னும் வரவில்லை. காட்டுவது கடைசி close விலை.", "Today's data is not in yet. Showing previous close."),
    ("Data பழையது", "Stale Data"),
    ("டிரேட் எடுக்க வேண்டாம்.", "Do not take trades."),
    ("Data போதவில்லை.", "Not enough data."),
    ("இலக்கு எட்டியது", "Target Hit"),
    ("ஸ்டாப் லாஸ் அடித்தது", "Stop Loss Hit"),
    ("வெளியேறுங்கள்.", "Exit trade."),
    ("இந்த வாய்ப்பு வேண்டாம்", "Skip This Setup"),
    ("ஸ்டாப் லாஸ் விலை உடைந்துவிட்டது. எடுக்காதே.", "Stop loss was already breached. Skip it."),
    ("இப்போ டிரேட் எடுக்கலாம்", "Trade Triggered"),
    ("SL கண்டிப்பா போடு.", "Always place Stop Loss."),
    ("விலை தாண்டிவிட்டது", "Price Moved Far"),
    ("துரத்தி வாங்க வேண்டாம்.", "Do not chase the price."),
    ("கால் டிரேட் ஓடுகிறது", "CALL Trade Running"),
    ("புட் டிரேட் ஓடுகிறது", "PUT Trade Running"),
    ("Entry ஏற்கனவே ஆகிவிட்டது. புதிதாக நுழைய வேண்டாம்.", "Entry already triggered. Avoid re-entering."),
    ("கால் டிரேட் வரப்போகிறது", "CALL Setup Ready"),
    ("புட் டிரேட் வரப்போகிறது", "PUT Setup Ready"),
    ("வரை சந்தையை கவனியுங்கள்.", "Watch the market until then."),
    ("புதிய டிரேட் வேண்டாம்.", "No new trades now."),
    ("முந்தைய நாள் முடிவு", "Previous close"),
    ("09:15-ல் open பார்த்து, 09:30-க்குப் பிறகு setup வரும்.", "Watch 09:15 open; setups start after 09:30."),
    ("கடைசி data", "Last data"),
    ("CALL பக்கம் பலம்", "Strong CALL Bias"),
    ("PUT பக்கம் பலம்", "Strong PUT Bias"),
    ("தெளிவு இல்லை, காத்திரு", "No Clear Bias · Wait"),
    ("அதிக பலம்", "Very Strong"),
    ("நல்ல பலம்", "Strong"),
    ("நடுத்தரம்", "Moderate"),
    ("பலவீனம்", "Weak"),
    ("அதிகமா வாங்கியாச்சு, துரத்தாதே", "Overbought — don't chase"),
    ("அதிகமா வித்தாச்சு, துரத்தாதே", "Oversold — don't chase"),
    ("வாங்குவோர் பலம்", "Strong buyers"),
    ("விற்போர் பலம்", "Strong sellers"),
    ("momentum இல்லை", "Low momentum"),
    ("பலமான ஏற்றம், கால் பக்கம்", "Strong Gap Up · CALL side"),
    ("லேசான ஏற்றம், கால் பக்கம்", "Mild Gap Up · CALL side"),
    ("தெளிவு இல்லை, டிரேட் வேண்டாம்", "Flat · No clear bias"),
    ("லேசான இறக்கம், புட் பக்கம்", "Mild Gap Down · PUT side"),
    ("பலமான இறக்கம், புட் பக்கம்", "Strong Gap Down · PUT side"),
    ("டிரெண்டுடன் ஒத்துப்போகிறது", "With trend"),
    ("டிரெண்டுக்கு எதிர், கவனம்", "Counter-trend, caution"),
    ("உடைந்தது, துரத்த வேண்டாம்", "Broke out, do not chase"),
    ("கால் பக்கம்", "CALL side"),
    ("புட் பக்கம்", "PUT side"),
    ("தெளிவு இல்லை", "Unclear"),
    ("டிரெண்ட் ஏற்றம்", "Trend UP"),
    ("டிரெண்ட் இறக்கம்", "Trend DOWN"),
    ("விலை 50 MA-க்கு மேலே", "Price above 50 MA"),
    ("விலை 50 MA-க்கு கீழே", "Price below 50 MA"),
    ("ஏற்றம்", "Bullish"),
    ("இறக்கம்", "Bearish"),
    ("மேலே போனால்", "if above"),
    ("கீழே போனால்", "if below"),
    ("உடைந்தால் அல்லது pullback-ல்", "breakout or pullback"),
    ("நடுவில் trade வேண்டாம்.", "avoid trading inside range."),
    ("ஸ்டாப் லாஸ்", "Stop Loss"),
    ("இலக்கு", "Target"),
    ("நுழைவு", "Entry"),
    ("வலிமை", "Strength"),
    ("இன்று", "Today"),
    ("கவனம்", "Caution"),
    ("கடைசி:", "Last:"),
    ("கேண்டில்:", "Candle:"),
    ("இன்று சரி", "Right today"),
    ("சந்தை முன் நேரம்", "Pre-Open"),
    ("பக்கம்", "side"),
    ("வேல் நண்பன்", "Vel Nanban"),
    ("வெற்றி வேல்", "Vetri Vel"),
    ("முருகன் துணை", "Murugan Grace"),
    ("வந்துட்டியா! நான் ரெடிடா.", "ready to go!"),
    ("வந்துட்டியா! நான் ரெடி.", "ready to go!"),
    ("key இல்லை", "No key"),
)


def english(x):
    """Switch live Tamil strings into clean English for full-page English mode."""
    if isinstance(x, str):
        out = x
        for ta, en in ENGLISH_PHRASES:
            if ta in out:
                out = out.replace(ta, en)
        return out
    if isinstance(x, dict):
        return {k: v if k in ("name", "kind", "audio", "state", "result", "pro") else english(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [english(v) for v in x]
    return x


def chat(text, name, indexes):
    """Natural casual Tanglish/Tamil/English human buddy replies (fallback when AI key unavailable)."""
    t = text.lower().strip()
    has = lambda *w: any(found(x, t) for x in w)
    pick = random.choice
    if not any(w in t for w in ("loss aa", "loss ஆ", "நஷ்ட", "lost", "poch", "போச்சு", "all in", "recover")):
        if reply := data_reply(t, indexes):
            return "alert", reply
    reply, handled = special(f" {t} ", indexes)
    if reply:
        return "alert", reply
    if handled and has(*WHY) and (has(*MARKET)):
        plans = [f"{E.NAMES[i['name']]}: {i['adv']['plan']}" for i in indexes if i.get("adv")]
        if plans:
            return "alert", "சரியான காரணம் app data-ல இல்லடா. Chart சொல்றது: " + " ".join(plans)
    if handled:      # விளக்கம் / காரணம் கேள்வி: சம்பந்தமில்லாத ஆறுதல் பதில் சொல்லாதே
        return "calm", "இதுக்கு சரியா விளக்கம் சொல்ல AI வேணும்டா. AI key / internet check பண்ணு."
    if has("loss", "நஷ்ட", "lost", "poch", "போச்சு", "red"):
        return "sad", pick([
            f"புரியுதுடா {name}, கொஞ்சம் கஷ்டமா தான் இருக்கும். இன்னைக்கு விட்டுடு, விட்டத உடனே பிடிக்க ஓடாத.",
            f"பரவால்லடா {name}, market-ல இதெல்லாம் சகஜம். கொஞ்சம் break எடு, cool ஆனதும் நாளைக்கு fresh ஆ பாக்கலாம்.",
        ])
    if has("profit", "லாபம்", "win", "green", "hit", "அடிச்ச", "ஜெயிச்ச"):
        return "happy", pick([
            f"செம்ம மாஸ் {name}! லாபத்தை பத்திரமா protect பண்ணு, overconfident ஆகிடாதடா.",
            f"அப்படி போடு {name}! வெற்றி வேல் தான்! கொஞ்சம் calm ஆ இருந்து discipline ஆ தொடருடா.",
        ])
    if has("kovam", "கோவம்", "kaduppu", "கடுப்பு", "angry", "irritat", "tension", "stress"):
        return "calm", pick([
            "கோவத்துல மட்டும் ட்ரேட் எடுக்காதடா. அஞ்சு நிமிஷம் எழுந்து போய் தண்ணி குடிச்சிட்டு வா.",
            "கொஞ்சம் deep breath எடுடா, tension ஆனா decision தப்பாகும். நான் இருக்கேன், cool ஆ இரு.",
        ])
    if has("all in", "full amount", "ஃபுல்", "recover", "double", "loan", "borrow", "revenge"):
        return "angry", pick([
            f"டேய் {name}! அந்த வேலை வேண்டாம். மொத்த காசையும் போடாத.",
            f"நிறுத்துடா {name}! Revenge trade பண்ணா இன்னும் பிரச்சனை ஆகும். உன் capital முக்கியம்!",
        ])
    if has("fear", "bayam", "பயம்", "scared", "fomo", "miss"):
        return "calm", pick([
            f"பயப்படாதடா {name}, ஒரு chance miss ஆனா அடுத்த chance கண்டிப்பா வரும். துரத்தவே வேண்டாம்.",
            "FOMO-ல மட்டும் நுழையாதடா. Clear setup வந்தா நிம்மதியா எடுக்கலாம்.",
        ])
    if has("muruga", "murugan", "முருகா", "முருகன்", "vel", "வேல்", "vetri", "kandhan", "arogara"):
        return "love", pick([
            f"வெற்றி வேல் முருகனுக்கு அரோகரா! எப்போதும் உன் பக்கத்துல இருக்கேன்டா {name}.",
            f"முருகன் துணை இருக்க கவலையே படாத {name}! பொறுமையா, சரியா போனா வெற்றி நிச்சயம்.",
        ])
    if has("epdi iruka", "eppadi iruka", "how are you", "எப்படி இருக்க", "nalla irukiya") and not has("market", "மார்க்கெட்", "nifty", "நிஃப்டி", "sensex", "சென்செக்ஸ்", "trade", "ட்ரேட்"):
        return "happy", pick([
            f"நான் செம்மயா இருக்கேன்டா! நீ எப்படி இருக்க {name}?",
            f"சூப்பரா இருக்கேன் macha! Coffee குடிச்சியா? நீ எப்படி போயிட்டு இருக்கு {name}?",
        ])
    if has("saptiya", "சாப்டியா", "saapt", "coffee", "tea", "chai", "breakfast", "lunch", "dinner"):
        return "happy", pick([
            f"நான் chart உம் signal உம் தான்டா சாப்பிடறேன்! நீ சாப்டியா {name}?",
            f"எனக்கு நல்ல setup பார்த்தாலே வயிறு நிறைஞ்சிடும்டா! நீ மறக்காம சாப்பிடு {name}.",
        ])
    if has("tired", "thookkam", "தூக்கம்", "bore", "போர்", "sleepy", "lazy"):
        return "calm", pick([
            "கொஞ்சம் எழுந்து நடடா, முகத்தை கழுவிட்டு வா. சிக்னல் வந்தா நான் கூப்பிடறேன்.",
            "Bore அடிக்குதாடா? Light ஆ stretch பண்ணு, market calm ஆ இருக்கும்போது நாமளும் calm ஆ இருப்போம்.",
        ])
    if has("love", "thanks", "thank you", "நன்றி", "super", "சூப்பர்", "mass", "semma", "awesome", "nice", "good job", "cute"):
        return "love", pick([
            f"நானும் தான்டா {name}! நீ பொறுமையா ட்ரேட் பண்ணா அதுவே எனக்கு சந்தோஷம்.",
            f"அட thanks எதுக்குடா {name}! உனக்கு எப்பவும் வேல் துணை.",
        ])
    if has("yaaru", "who are you", "un peru", "your name", "நீ யார்"):
        return "love", f"நான் உன் வேல் நண்பன் {name}! முருகன் அருளோட market பாக்கவும் பேசவும் கூடவே இருக்கேன்."
    if has("joke", "comedy", "laugh", "fun", "சிரிப்பு"):
        return "happy", "ஒரு trader கிட்ட 'உங்க hobby என்ன?'ன்னு கேட்டாங்க. அவன் 'chart பார்த்துட்டு wait பண்ணி, wait பண்ணாம loss பண்றது!'ன்னான்! நாம அப்படி இருக்கக் கூடாதுடா!"
    if has("good morning", "gm", "காலை வணக்கம்"):
        return "love", f"காலை வணக்கம்டா {name}! முருகன் துணை. Fresh mind ஓட சார்ட் பாப்போம்."
    if has("good night", "gn", "bye", "tata", "போறேன்"):
        return "love", f"சரிடா {name}, நிம்மதியா rest எடு! நாளைக்கு fresh ஆ பாக்கலாம். வெற்றி வேல்!"
    if re.search(r"\b(hi|hello|hey|yo|bro|macha|machan|machi|da)\b", t) or has("ஹாய்", "vanakkam", "வணக்கம்"):
        return "love", pick([
            f"வாடா {name}! என்ன விஷயம்?",
            f"ஹேய் {name}! சொல்லுடா, market பாக்கலாமா இல்ல சும்மா பேசலாமா?",
        ])
    return "calm", pick([
        "சரியா புரியலடா. மார்க்கெட் பத்தியா கேக்குற, இல்ல வேற ஏதாவதா?",
        f"சொல்லு {name}, கொஞ்சம் தெளிவா சொல்லுடா — Nifty, Sensex, analysis பத்தியா இல்ல casual ஆ பேசணுமா?",
    ])


def exit_line(s, last, name):
    """replay-ல் trade முடிந்தபோது. last = "EXIT: காரணம் (+12.0 pts)"."""
    who = E.NAMES[s]
    if "TARGET" in last:
        return "happy", f"சூப்பர்டா {name}! {who} டார்கெட் அடிச்சிடுச்சு.", True
    if "STOP-LOSS" in last:
        return "sad", f"பரவால்லடா {name}. {who} ஸ்டாப் லாஸ் அடிச்சிடுச்சு. வெளிய வா.", True
    return "calm", f"டேய், {who} ட்ரேட் முடிஞ்சது. வெளிய வா.", True
