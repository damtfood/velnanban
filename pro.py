"""Pro guide: நடப்பு candle, trend (5/15/60), market நிலை, VIX, risk, journal. Signal விதியை மாற்றாது."""
import csv, datetime as dt, math
import numpy as np
import pandas as pd
import engine as E

VIX = "^INDIAVIX"
DELTA = 0.5          # ATM option சுமாராக index-ன் பாதி நகரும் (தோராயம்)
MAX_SL = 2
FIELDS = "date time symbol side state entry sl target exit pts vix trend5 trend15 regime note".split()
TA = {"UP": "ஏற்றம் ▲", "DOWN": "இறக்கம் ▼", "SIDE": "பக்கவாட்டு ↔"}
EN = {"UP": "Up ▲", "DOWN": "Down ▼", "SIDE": "Sideways ↔"}


def trend(close):
    if len(close) < 21:
        return "SIDE"
    fast, slow, last = close.ewm(span=9, adjust=False).mean().iloc[-1], close.ewm(span=21, adjust=False).mean().iloc[-1], close.iloc[-1]
    return "UP" if last > fast > slow else "DOWN" if last < fast < slow else "SIDE"


def higher(b, minutes):
    return b.Close.resample(f"{minutes}min", origin="start_day", offset="9h15min").last().dropna()


def atr(b, n=14):
    prev = b.Close.shift()
    tr = pd.concat([b.High - b.Low, (b.High - prev).abs(), (b.Low - prev).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()


def adx(b, n=14):
    up, down = b.High.diff(), -b.Low.diff()
    smooth = lambda s: s.ewm(alpha=1 / n, adjust=False).mean()
    base = smooth(atr(b, 1).fillna(0)).replace(0, np.nan)
    plus = smooth(up.where((up > down) & (up > 0), 0.0)) / base
    minus = smooth(down.where((down > up) & (down > 0), 0.0)) / base
    dx = ((plus - minus).abs() / (plus + minus).replace(0, np.nan)).fillna(0) * 100
    value = smooth(dx).iloc[-1]
    return 0.0 if math.isnan(value) else float(value)


def candle(b, raw, now):
    """இப்போது உருவாகும் candle; சந்தை இல்லையென்றால் None."""
    start = b.index[-1] + pd.Timedelta(minutes=E.TF)
    live = raw[(raw.index >= start) & (raw.index < start + pd.Timedelta(minutes=E.TF)) & (raw.index <= now)]
    if not len(live):
        return None
    o, h, l, c = float(live.Open.iloc[0]), float(live.High.max()), float(live.Low.min()), float(live.Close.iloc[-1])
    rng = max(h - l, 1e-9)
    body = abs(c - o) / rng
    top, bottom = (h - max(o, c)) / rng, (min(o, c) - l) / rng
    side = "UP" if c > o else "DOWN" if c < o else "SIDE"
    if body < 0.25:
        ta, en = "முடிவு இல்லாத candle (சின்ன body)", "Indecision candle (small body)"
    elif body > 0.6:
        ta, en = ("வாங்குவோர் பலம்", "Buyers in control") if side == "UP" else ("விற்போர் பலம்", "Sellers in control")
    elif top > 0.4:
        ta, en = "மேலே தள்ளுபடி (upper wick)", "Rejected from the top"
    elif bottom > 0.4:
        ta, en = "கீழே support (lower wick)", "Bought from the bottom"
    else:
        ta, en = "சாதாரண candle", "Normal candle"
    size = atr(b).iloc[-1]
    left = max(0, int((start + pd.Timedelta(minutes=E.TF) - now).total_seconds()))
    return dict(side=side, ta=ta, en=en, body=round(body * 100), left=left,
                times=round(float(rng / size), 1) if size and not math.isnan(size) else 0)


def lots(entry, sl, max_loss, lot):
    per_lot = abs(entry - sl) * DELTA * lot
    return int(max_loss // per_lot) if per_lot > 0 else 0


def spread(name, side, entry, target):
    """Module 6: bull call / bear put spread. Premium app-க்கு தெரியாது; strike மட்டும்."""
    step = {"NIFTY 50": 50, "SENSEX": 100}.get(name)
    if not step:
        return None
    buy = int(round(entry / step) * step)
    sell = int(round(target / step) * step)
    if (sell - buy) * side < step:
        sell = buy + side * step
    kind = "CE" if side > 0 else "PE"
    return f"{'Bull Call' if side > 0 else 'Bear Put'} Spread: Buy {buy} {kind} + Sell {sell} {kind}"


def analyse(item, b, raw, now, vix, max_loss=0, lot=0):
    if len(b) < 30:
        return None
    t5, t15, t60 = trend(b.Close), trend(higher(b, 15)), trend(higher(b, 60))
    strength = adx(b)
    regime = "TREND" if strength >= 25 else "SIDE" if strength < 20 else "WEAK"
    card, levels = item.get("trade"), item.get("levels")
    out = dict(t5=t5, t15=t15, t60=t60, adx=round(strength), regime=regime, vix=vix, candle=candle(b, raw, now), risk=None)
    setup = None
    if card and card["state"] == "ENTRY":
        setup = (card["side"], card["entry"], card["sl"], card["target"], True)
    elif item.get("kind") in ("call", "put") and levels and len(levels) == 3 and "வரப்போகிறது" in item.get("title", ""):
        setup = (1 if item["kind"] == "call" else -1, *levels, False)

    closed = now.weekday() > 4 or not "09:15" <= f"{now:%H:%M}" < "15:30"
    note = item.get("note", "")
    bad = item.get("title") == "Data பழையது" or "தாமதம்" in note or "Yahoo" in note
    blocked = item.get("blocked")
    if blocked and not (card and card["state"] == "ENTRY") and not closed:
        setup = None
        ta, en = f"{blocked}: புது trade வேண்டாம்.", f"New trades blocked: {blocked}."
    elif closed:
        ta, en = "சந்தை மூடியுள்ளது. இப்போது trade இல்லை.", "Market closed. No trade now."
    elif bad:
        ta, en = "Data தாமதம். Trade வேண்டாம்; broker app-ல் விலை பாரு.", "Data is delayed. Do not trade; check your broker app."
    elif card and card["state"] == "EXIT":
        ta = f"Trade முடிந்தது ({card['pts']:+.1f} points). உடனே அடுத்த trade தேடாதே."
        en = f"Trade closed ({card['pts']:+.1f} points). Do not rush into another."
    elif not setup and item.get("losses", 0) >= MAX_SL:
        ta, en = f"இன்று {item['losses']} நஷ்ட trade. இன்றைக்கு நிறுத்து.", f"{item['losses']} losing trades today. Stop for the day."
    elif setup:
        side, entry, sl, target, live = setup
        name, word = ("CALL", "மேலே") if side > 0 else ("PUT", "கீழே")
        if live:
            ta = f"{name} trade ஓடுகிறது. Stop loss {sl:,.2f}, target {target:,.2f}. Stop loss-ஐ நகர்த்தாதே."
            en = f"{name} trade is running. Stop loss {sl:,.2f}, target {target:,.2f}. Do not move the stop."
        else:
            ta = f"{name} தயார்: {entry:,.2f} {word} போனால் மட்டும் எடு. Stop loss {sl:,.2f}, target {target:,.2f}."
            en = f"{name} setup: enter only {'above' if side > 0 else 'below'} {entry:,.2f}. Stop loss {sl:,.2f}, target {target:,.2f}."
        out["spread"] = spread(item.get("name"), side, entry, target)
        if live and sl == entry:
            ta += " Stop loss entry-ல் (இனி index-ல் risk இல்லை, slippage தவிர)."
            en += " Stop is at entry (no index risk left, apart from slippage)."
        if max_loss > 0 and lot > 0 and sl != entry:
            n = lots(entry, sl, max_loss, lot)
            out["risk"] = dict(lots=n, loss=round(n * abs(entry - sl) * DELTA * lot))
            if not n and not live:
                ta = f"{name} setup இருக்கு, ஆனால் 1 lot-க்கே உங்க max loss தாண்டும். எடுக்காதே."
                en = f"{name} setup exists, but even 1 lot exceeds your max loss. Skip it."
    else:
        why_ta, why_en = ("market பக்கவாட்டில்", "market is sideways") if regime == "SIDE" else \
            ("5, 15 நிமிட trend ஒத்துப்போகவில்லை", "5 and 15 minute trends disagree") if t5 != t15 else \
            ("setup இன்னும் வரவில்லை", "no setup yet")
        ta, en = f"காத்திரு: {why_ta}.", f"Wait: {why_en}."
    out.update(ta=ta, en=en)
    return out


class Journal:
    """Entry / exit-ஐ CSV-ல் சேமி; ஒவ்வொரு 5 நிமிட candle-ஐயும் பின்னாளில் test செய்ய சேமி."""

    def __init__(self, folder):
        self.path, self.folder = folder / "journal.csv", folder
        self.rows = self._read()
        self.seen = {self._key(r) for r in self.rows}
        self.bars = {}

    def _read(self):
        try:
            with open(self.path, newline="", encoding="utf-8-sig") as f:
                return list(csv.DictReader(f))
        except OSError:
            return []

    @staticmethod
    def _key(r):
        return r["date"], r["symbol"], r["state"], f"{float(r['entry']):.2f}"

    @staticmethod
    def _append(path, fields, row):
        new = not path.exists()
        with open(path, "a", newline="", encoding="utf-8-sig" if new else "utf-8") as f:
            w = csv.DictWriter(f, fields)
            if new:
                w.writeheader()
            w.writerow(row)

    def record(self, symbol, card, pro, now):
        if not card or card.get("warn"):
            return
        row = dict(date=f"{now:%Y-%m-%d}", time=f"{now:%H:%M}", symbol=symbol, side="CALL" if card["side"] > 0 else "PUT",
                   state=card["state"], entry=card["entry"], sl=card.get("sl", ""), target=card.get("target", ""),
                   exit=card.get("exit", ""), pts=card.get("pts", ""), vix=pro.get("vix") or "",
                   trend5=pro["t5"], trend15=pro["t15"], regime=pro["regime"], note=card.get("result", ""))
        if self._key(row) not in self.seen:
            self._append(self.path, FIELDS, row)
            self.seen.add(self._key(row))
            self.rows.append({k: str(v) for k, v in row.items()})

    def candle(self, symbol, b, vix):
        t = b.index[-1]
        if self.bars.get(symbol) == t or t.date() != dt.datetime.now(E.IST).date():
            return
        self.bars[symbol] = t
        x = b.iloc[-1]
        self._append(self.folder / f"candles-{t:%Y-%m}.csv", "time symbol open high low close vix".split(),
                     dict(time=t.isoformat(), symbol=symbol, open=x.Open, high=x.High, low=x.Low, close=x.Close, vix=vix or ""))

    def summary(self):
        pts = [float(r["pts"]) for r in self.rows if r["state"] == "EXIT" and r["pts"]]
        return dict(trades=len(pts), wins=sum(p > 0 for p in pts), net=round(sum(pts), 1), file=str(self.path))
