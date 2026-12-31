"""Compare-ku mattum (5 nimidam). Live signal idhai use pannaadhu. Ovvonnum candle i varaikkum mattume paarkkum."""
import datetime as dt
import numpy as np

NAMES = {"app": "App (ippo irukkum vidhi)", "ema": "EMA 9/21 Pullback", "orb": "Opening Range Breakout",
         "momo": "RSI + MACD", "sweep": "Previous Day High/Low Sweep"}
ORB_END = dt.time(9, 30)


def finders(b, day):
    """{key: find(i) -> (side, why, score)}. 'app' = None (engine-in sondha vidhi)."""
    o, h, l, c = (b[k].to_numpy(dtype=np.float64) for k in ("Open", "High", "Low", "Close"))
    ema = lambda n: b.Close.ewm(span=n, adjust=False).mean()
    e9, e21 = ema(9).to_numpy(), ema(21).to_numpy()
    m = ema(12) - ema(26)
    macd, sig = m.to_numpy(), m.ewm(span=9, adjust=False).mean().to_numpy()
    ma50, rsi = b.ma50.to_numpy(), b.rsi.to_numpy()
    dates, times = b.index.date, b.index.time
    opening = (dates == day) & (times < ORB_END)
    old = dates < day
    orh, orl = (h[opening].max(), l[opening].min()) if opening.sum() == 3 else (np.nan, np.nan)
    if old.any():
        prev = dates == dates[old][-1]
        pdh, pdl = h[prev].max(), l[prev].min()
    else:
        pdh = pdl = np.nan

    def pick(name, up, down):
        return (1, name, 0) if up else (-1, name, 0) if down else (0, "", 0)

    def pullback(i):
        return pick("EMA Pullback",
                    e9[i] > e21[i] > e21[i - 1] and c[i] > ma50[i] and l[i] <= e9[i] < c[i] and c[i] > o[i],
                    e9[i] < e21[i] < e21[i - 1] and c[i] < ma50[i] and h[i] >= e9[i] > c[i] and c[i] < o[i])

    def orb(i):
        return pick("ORB", c[i - 1] <= orh < c[i], c[i - 1] >= orl > c[i])

    def momentum(i):
        return pick("RSI+MACD", macd[i] > sig[i] and macd[i - 1] <= sig[i - 1] and rsi[i] > 55,
                    macd[i] < sig[i] and macd[i - 1] >= sig[i - 1] and rsi[i] < 45)

    def sweep(i):
        return pick("Sweep", l[i] < pdl < c[i] and c[i] > o[i], h[i] > pdh > c[i] and c[i] < o[i])

    return dict(app=None, ema=pullback, orb=orb, momo=momentum, sweep=sweep)
