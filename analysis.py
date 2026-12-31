"""5 நிமிட candle-ல் trend / momentum / level அலசல். Indication மட்டும்."""
import math


def _ok(v):
    return v is not None and not (isinstance(v, float) and (math.isnan(v) or math.isinf(v)))


def advice(b, day):
    today, old = b[b.index.date == day], b[b.index.date < day]
    if len(today) < 2 or old.empty or len(b) < 22:
        return None
    c, price = b.Close, float(today.Close.iloc[-1])
    if not _ok(price) or price <= 0:
        return None
    fast = float(c.ewm(span=9, adjust=False).mean().iloc[-1])
    slow = float(c.ewm(span=21, adjust=False).mean().iloc[-1])
    d = c.diff()
    up = float(d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean().iloc[-1])
    down = float((-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean().iloc[-1])
    rsi = 100.0 * up / (up + down) if (up + down) > 0 else 50.0
    prev = old[old.index.date == old.index.date[-1]]
    prev_h, prev_l, prev_c = float(prev.High.max()), float(prev.Low.min()), float(prev.Close.iloc[-1])
    pivot = (prev_h + prev_l + prev_c) / 3.0
    r1, s1 = 2 * pivot - prev_l, 2 * pivot - prev_h
    st = float(b.st.iloc[-1]) if "st" in b else float("nan")
    ma50 = float(b.ma50.iloc[-1]) if "ma50" in b else float("nan")
    ha = int(b.ha.iloc[-1]) if "ha" in b and _ok(float(b.ha.iloc[-1])) else 0
    sdir = int(b.sdir.iloc[-1]) if "sdir" in b and _ok(float(b.sdir.iloc[-1])) else 0
    checks = [
        ("Supertrend", (int(price > st) - int(price < st)) if _ok(st) else 0),
        ("EMA 9/21", (int(fast > slow) - int(fast < slow)) if (_ok(fast) and _ok(slow)) else 0),
        ("RSI", int(rsi > 55) - int(rsi < 45)),
        ("Pivot", int(price > pivot) - int(price < pivot)),
        ("Heikin-Ashi", ha),
        ("SAR", sdir),
        ("50 MA", (int(price > ma50) - int(price < ma50)) if _ok(ma50) else 0),
    ]
    score = int(sum(v for _, v in checks))
    aligned = sum(1 for _, v in checks if (v > 0 if score > 0 else v < 0 if score < 0 else False))
    bias = "CALL பக்கம் பலம்" if score >= 5 else "PUT பக்கம் பலம்" if score <= -5 else "தெளிவு இல்லை, காத்திரு"
    strength = "அதிக பலம்" if abs(score) >= 6 else "நல்ல பலம்" if abs(score) >= 5 else "நடுத்தரம்" if abs(score) >= 3 else "பலவீனம்"
    t_hi, t_lo = float(today.High.max()), float(today.Low.min())
    levels = [prev_h, prev_l, pivot, r1, s1, t_hi, t_lo]
    above, below = [x for x in levels if _ok(x) and x > price], [x for x in levels if _ok(x) and x < price]
    sup = round(float(max(below))) if below else None
    res = round(float(min(above))) if above else None
    trend = "ஏற்றம்" if fast > slow else "இறக்கம்"
    force = "அதிகமா வாங்கியாச்சு, துரத்தாதே" if rsi > 70 else "அதிகமா வித்தாச்சு, துரத்தாதே" if rsi < 30 else \
        "வாங்குவோர் பலம்" if rsi > 55 else "விற்போர் பலம்" if rsi < 45 else "momentum இல்லை"
    if score >= 5:
        do = f"{res or 'today high'} உடைந்தால் அல்லது pullback-ல் CALL setup பார்."
    elif score <= -5:
        do = f"{sup or 'today low'} உடைந்தால் அல்லது pullback-ல் PUT setup பார்."
    else:
        do = f"{sup or '—'} - {res or '—'} நடுவில் trade வேண்டாம்."
    plan = f"Trend: {trend}. Momentum: {force}. Plan: {do}"
    day_range = round((t_hi - t_lo) / price * 100, 2) if price > 0 else 0.0
    return dict(plan=plan, bias=bias, score=score, aligned=aligned, strength=strength,
                rsi=round(float(rsi)), pivot=round(pivot), ema9=round(fast, 1), ema21=round(slow, 1),
                range_pct=day_range, support=sup, resist=res,
                checks=[[n, int(v)] for n, v in checks])
