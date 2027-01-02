"""Chart timeframe (1m - 1D): காட்டவும் trend alert-க்கும் மட்டும். Trade signal எப்போதும் 5m."""
import threading, time
import pandas as pd
import engine as E
import kite as K

FRAMES = (1, 3, 5, 15, 30, 60, 1440)
_daily, _busy = {}, set()


def daily_bars(ticker):
    """1 நாள் candle; பின்னணியில் 10 நிமிடத்துக்கு ஒருமுறை."""
    saved = _daily.get(ticker)
    if (not saved or time.time() - saved[0] > 600) and ticker not in _busy:
        _busy.add(ticker)

        def work():
            try:
                if k := K.N.keys(K.DIR):
                    K.feed._folder = K.DIR
                    K.feed.token(k, ticker)
                    df = K.N.history(k, ticker, "ONE_DAY", 300)
                else:
                    import yfinance as yf
                    df = yf.Ticker(ticker).history(period="1y", interval="1d").dropna(subset=["Close"])
                _daily[ticker] = (time.time(), df)
            except Exception:
                _daily[ticker] = (time.time() - 540, saved[1] if saved else None)
            finally:
                _busy.discard(ticker)

        threading.Thread(target=work, daemon=True).start()
    return saved[1] if saved else None


def bars(raw, now, tf, ticker):
    if tf == 1440:
        return daily_bars(ticker)
    cols = dict(Open="first", High="max", Low="min", Close="last")
    return raw.resample(f"{tf}min", origin="start_day", offset="9h15min").agg(cols).dropna()


def candles(df, tf, num):
    """UI chart வடிவம்: [time, O, H, L, C, ma50, supertrend, sar]."""
    d = df[["Open", "High", "Low", "Close"]]
    try:
        x = E.indicators(d)
        assert len(x)
    except Exception:
        x = d
    ma = d.Close.rolling(50, min_periods=1).mean()
    fmt = "%d/%m" if tf == 1440 else "%H:%M"
    out = []
    for t, row in x.tail(60).iterrows():
        extra = [row[c] if c in x.columns else None for c in ("st", "sar")]
        out.append([f"{t:{fmt}}", *map(num, (row.Open, row.High, row.Low, row.Close, ma.get(t, row.Close))),
                    *[None if v is None or pd.isna(v) else num(v) for v in extra]])
    return out
