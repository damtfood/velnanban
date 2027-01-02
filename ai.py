"""Google Gemini: பேச்சு/கேள்விக்கு மட்டும். Alert, entry, SL, target எல்லாம் engine.py தான்."""
import base64
import json, re, threading, urllib.error, urllib.request
from pathlib import Path
import startup

VERSION = "v22"
MODELS = ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.8-flash")   # ஒன்று இல்லையென்றால் அடுத்தது
state = ""                  # கடைசி AI முயற்சி: "" / "OK" / பிரச்சனை
URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
LOCAL = Path(__file__).with_name("gemini.txt")     # .gitignore-ல் உள்ளது
history = []                # கடைசி சில பேச்சு: "அப்புறம்?" போன்ற கேள்வி புரிய
_hist_lock = threading.Lock()


def key():
    for path in (startup.FILE.parent / "gemini.txt", LOCAL):
        try:
            if found := path.read_text(encoding="utf-8-sig").strip():
                return found
        except OSError:
            pass
    try:                          # build-ல் வைத்த key (Settings-ல் சொந்த key போட்டால் அதுவே முதலில்)
        import _embedded as m
        return bytes(a ^ b for a, b in zip(m.DATA, m.PAD)).decode()
    except Exception:
        return ""


def verify():
    """App திறந்ததும் key சரிபார் (model list மட்டும்; chat quota செலவாகாது)."""
    global state
    if not (api_key := key()):
        return
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models",
                                 headers={"x-goog-api-key": api_key})
    try:
        with urllib.request.urlopen(req, timeout=10):
            state = "OK"
    except urllib.error.HTTPError as e:
        state = "free limit தீர்ந்தது" if e.code == 429 else "key சரியா பாரு" if e.code in (400, 401, 403) else f"error {e.code}"
    except Exception:
        state = "net / பதில் பிரச்சனை"


def context(indexes):
    keep = ("name", "price", "change", "title", "text", "lines", "levels", "trades", "wins", "losses", "adv", "note")
    cards = [{k: i.get(k) for k in keep} for i in indexes]
    for c in cards:
        if c["title"] == "சந்தை மூடியுள்ளது":      # இவை entry/SL/target அல்ல
            c["pivot_support_resistance"], c["levels"] = c["levels"], None
    return json.dumps(cards, ensure_ascii=False, default=float)


def _clean_voice(text):
    text = re.sub(r"[*_`#]+", "", text)
    text = re.sub(r"\b(bro|machan|machi)\b", "macha", text, flags=re.I)
    text = re.sub(r"(ப்ரோ|மச்சி)(?![\u0b80-\u0bff])", "மச்சா", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def reply(text, name, indexes, api_key, info=None):
    try:
        import rules_enc as _r
    except Exception:
        import rules_src as _r
    rules = _r.template(name) + "APP INFO: " + json.dumps(info or {}, ensure_ascii=False, default=str) + "\nAPP DATA: " + context(indexes)
    if (info or {}).get("lang") == "en":
        rules += "\nIMPORTANT: The user switched to English. Reply like a warm casual Indian friend in simple natural English only (address them as dei or by name, never bro), speak like a warm real person in smooth everyday spoken language (no symbols or abbreviations), 1-2 short sentences (no markdown or emoji)."
    turn = {"role": "user", "parts": [{"text": text[:500]}]}
    with _hist_lock:
        recent_hist = list(history[-12:])
    body = {"systemInstruction": {"parts": [{"text": rules}]}, "contents": recent_hist + [turn],
            "generationConfig": {"maxOutputTokens": 800, "temperature": 0.4}}
    for n, model in enumerate(MODELS):
        req = urllib.request.Request(URL.format(model), json.dumps(body).encode(),
                                     {"Content-Type": "application/json", "x-goog-api-key": api_key})
        try:
            with urllib.request.urlopen(req, timeout=9) as r:
                parts = json.load(r)["candidates"][0]["content"]["parts"]
            break
        except urllib.error.HTTPError as e:
            if e.code not in (404, 429, 500, 503) or n == len(MODELS) - 1:
                raise
    out = _clean_voice(" ".join(p.get("text", "") for p in parts if not p.get("thought")))
    if not out:
        raise ValueError("empty reply")
    with _hist_lock:
        history.extend([turn, {"role": "model", "parts": [{"text": out}]}])
        del history[:-12]
    return out


def transcribe(wav, lang="ta-IN"):
    """Google speech தவறினால் Gemini-யால் குரலை எழுத்தாக்கு."""
    api_key = key()
    if not api_key:
        raise RuntimeError("Gemini key இல்லை")
    prompt = (f"Write exactly what is said in this audio ({'English' if lang == 'en-IN' else 'Tamil, may mix English'}). "
              "Output only the spoken words. If there is no clear speech, output nothing.")
    body = {"contents": [{"parts": [{"text": prompt},
                                    {"inline_data": {"mime_type": "audio/wav", "data": base64.b64encode(wav).decode()}}]}],
            "generationConfig": {"temperature": 0}}
    for n, model in enumerate(MODELS):
        req = urllib.request.Request(URL.format(model), json.dumps(body).encode(),
                                     {"Content-Type": "application/json", "x-goog-api-key": api_key})
        try:
            with urllib.request.urlopen(req, timeout=12) as r:
                parts = json.load(r)["candidates"][0].get("content", {}).get("parts", [])
            return " ".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
        except urllib.error.HTTPError as e:
            if e.code not in (404, 429, 500, 503) or n == len(MODELS) - 1:
                raise


def translate(text):
    """English mode: தமிழ் alert -> English. எண்கள் மாறினால் / AI இல்லையென்றால் தமிழே."""
    api_key = key()
    if not api_key or not any("\u0b80" <= ch <= "\u0bff" for ch in text):
        return text
    body = {"contents": [{"role": "user", "parts": [{"text":
            "Translate this Tamil trading alert to short natural English. Keep every number exactly. Call/Put stay as is. Output only the translation:\n" + text}]}]}
    try:
        req = urllib.request.Request(URL.format(MODELS[0]), json.dumps(body).encode(),
                                     {"Content-Type": "application/json", "x-goog-api-key": api_key})
        with urllib.request.urlopen(req, timeout=6) as r:
            out = "".join(p.get("text", "") for p in json.load(r)["candidates"][0]["content"]["parts"]).strip()
        numbers = lambda s: sorted(re.findall(r"\d+(?:\.\d+)?", s.replace(",", "")))
        return out if out and numbers(out) == numbers(text) else text
    except Exception:
        return text


def chat(text, name, indexes, fallback, info=None):
    """fallback = (mood, reply) பழைய keyword பதில்; key இல்லை / AI தவறினால் அதுவே, காரணத்துடன்."""
    global state
    api_key = key()
    if not api_key:
        state = "key இல்லை"
        return fallback[0], f"AI key இல்லடா. {fallback[1]}"
    try:
        out = reply(text, name, indexes, api_key, info)
        state = "OK"
        return fallback[0], out
    except urllib.error.HTTPError as e:
        state = {429: "free limit தீர்ந்தது", 400: "key சரியா பாரு", 401: "key சரியா பாரு",
                 403: "key சரியா பாரு"}.get(e.code, f"error {e.code}")
    except Exception:
        state = "net / பதில் பிரச்சனை"
    return fallback[0], f"AI கிடைக்கல, {state}. {fallback[1]}"


if __name__ == "__main__":          # check-gemini.bat: key வேலை செய்கிறதா
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        print("OK:", reply("hi macha", "macha", [], key()))
    except urllib.error.HTTPError as e:
        print("FAIL", e.code, e.read().decode(errors="replace")[:600])
    except Exception as e:
        print("FAIL", repr(e))
