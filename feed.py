"""Angel One live feed: background-ல் data எடுத்து நினைவில் வைக்கும். App எதுவும் network-க்காக காத்திருக்காது.
Read மட்டும்; order function எதுவும் இல்லை."""
import datetime as dt, json, threading, time, urllib.request
import pandas as pd
import angel as N
import engine as E
import options
import ws

HISTORY_SEC, RETRY_SEC, TICK_SEC, FRESH = 90, 10, 1.0, 5
_lock = threading.Lock()
_master, _master_lock = {}, threading.Lock()
want, bars, price, errors, due = set(), {}, {}, {}, {}
_keys, _folder, _started = None, None, False


def master(exch):
    """{tradingsymbol: token}. Login தேவையில்லை."""
    today = dt.datetime.now(E.IST).date()
    with _master_lock:
        if _master.get("day") != today:
            with urllib.request.urlopen(options.MASTER, timeout=90) as r:
                data = json.load(r)
            table = {}
            for x in data:
                if x.get("exch_seg") in ("NSE", "BSE"):
                    table.setdefault(x["exch_seg"], {})[x["symbol"]] = str(x["token"])
            _master.update(day=today, table=table)
        return _master["table"].get(exch, {})


def token(k, ticker):
    """Ticker -> (exchange, Angel token). Stock token ஒரு முறை தேடி file-ல் சேமிக்கும்."""
    if ticker in N.TOKENS:
        return N.TOKENS[ticker]
    path = _folder / "angel_tokens.json" if _folder else None
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        saved = {}
    if ticker not in saved:
        name, _, suffix = ticker.rpartition(".")
        exch = "BSE" if suffix == "BO" else "NSE"
        names = [name] if exch == "BSE" else [f"{name}-EQ", f"{name}-BE", f"{name}-SM"]
        found, error = {}, None
        try:
            N.login(k)
            rows = N.post(k, "secure/angelbroking/order/v1/searchScrip", {"exchange": exch, "searchscrip": name}) or []
            found = {r["tradingsymbol"]: str(r["symboltoken"]) for r in rows}
        except Exception as ex:
            error = ex
        if not any(n in found for n in names):       # search API தவறினால் Angel-ன் public symbol பட்டியல்
            try:
                found = master(exch)
            except Exception as ex:
                raise RuntimeError(str(error or ex)) from None
        hit = next((found[n] for n in names if n in found), None)
        if not hit:
            raise LookupError(f"Angel-ல் {name} ({exch}) symbol இல்லை")
        saved[ticker] = [exch, hit]
        if path:
            path.write_text(json.dumps(saved), encoding="utf-8")
    N.TOKENS[ticker] = tuple(saved[ticker])
    return N.TOKENS[ticker]


def market_open(now):
    return now.weekday() < 5 and dt.time(9, 15) <= now.time() < dt.time(15, 30)


def add_tick(df, value, now):
    """இப்போதைய விலையை நடப்பு 1 நிமிட candle-ல் சேர்."""
    df, t = df.copy(), pd.Timestamp(now).floor("min")
    if len(df) and df.index[-1] >= t:
        t = df.index[-1]
        df.loc[t, ["High", "Low", "Close"]] = max(df.High.iloc[-1], value), min(df.Low.iloc[-1], value), value
    else:
        df.loc[t, ["Open", "High", "Low", "Close"]] = value
    return df


def refresh_history(k):
    for ticker in list(want):
        if time.monotonic() < due.get(ticker, 0):
            continue
        try:
            token(k, ticker)
            new = N.history(k, ticker)
            if new.empty:
                raise RuntimeError("Angel data காலி")
            with _lock:
                old = bars.get(ticker)
                if old is not None:
                    new = pd.concat([new, old[old.index > new.index[-1]]])
                bars[ticker] = new
            errors.pop(ticker, None)
            due[ticker] = time.monotonic() + HISTORY_SEC
        except Exception as ex:
            errors[ticker] = str(ex)[:60]
            due[ticker] = time.monotonic() + RETRY_SEC


def on_tick(exch, tok, value):
    """WebSocket விலை."""
    now = dt.datetime.now(E.IST)
    with _lock:
        for ticker in list(want):
            if N.TOKENS.get(ticker) == (exch, tok):
                _apply(ticker, value, now)


def _apply(ticker, value, now):
    price[ticker] = (time.monotonic(), value)
    # விடுமுறை நாளில் பழைய விலையால் போலி candle வேண்டாம்: 9:25-க்குள் இன்றைய candle இருக்கணும்
    if ticker in bars and market_open(now) and (now.time() < dt.time(9, 25) or bars[ticker].index[-1].date() == now.date()):
        bars[ticker] = add_tick(bars[ticker], value, now)


def refresh_price(k):
    """எல்லா stock-ம் ஒரே request-ல்."""
    known = {t: N.TOKENS[t] for t in list(want) if t in N.TOKENS}
    if not known or all(time.monotonic() - price.get(t, (0, 0))[0] < 2 for t in known):
        return
    N.login(k)
    asked = {}
    for exch, tok in known.values():
        asked.setdefault(exch, []).append(tok)
    try:
        data = N.post(k, "secure/angelbroking/market/v1/quote/", {"mode": "LTP", "exchangeTokens": asked})
    except Exception as ex:
        errors.update(dict.fromkeys(known, str(ex)[:60]))
        raise
    got = {(q["exchange"], str(q["symbolToken"])): float(q["ltp"]) for q in data["fetched"]}
    now = dt.datetime.now(E.IST)
    with _lock:
        for ticker, key in known.items():
            if key in got:
                _apply(ticker, got[key], now)


def _run(job, pause):
    while True:
        try:
            if _keys:
                job(_keys)
        except Exception as ex:
            if getattr(ex, "code", None) == 401:      # session காலாவதி: மறுபடி login
                N.session["jwt"] = None
            time.sleep(2)
        time.sleep(pause)


def watch(k, folder, ticker):
    global _keys, _folder, _started
    _keys, _folder = k, folder
    want.add(ticker)
    with _lock:
        if _started:
            return
        _started = True
    threading.Thread(target=_run, args=(refresh_history, 0.3), daemon=True).start()
    threading.Thread(target=_run, args=(refresh_price, TICK_SEC), daemon=True).start()
    ws.start(lambda: _keys, lambda: {N.TOKENS[t] for t in list(want) if t in N.TOKENS}, on_tick)


def quote(ticker):
    """கடந்த சில விநாடிக்குள் வந்த விலை மட்டும்; பழையது என்றால் None."""
    hit = price.get(ticker)
    return hit[1] if hit and time.monotonic() - hit[0] <= FRESH else None


def fetch(k, folder, ticker):
    """(data, source). காத்திருக்காது."""
    watch(k, folder, ticker)
    with _lock:
        df = bars.get(ticker)
    if df is None:
        raise RuntimeError(errors.get(ticker) or "Angel data வருகிறது...")
    if market_open(dt.datetime.now(E.IST)) and quote(ticker) is None:
        return df, "Angel விலை தாமதம் " + errors.get(ticker, "")
    return df, "Angel One (live)"


def forget(ticker):
    want.discard(ticker)
    with _lock:
        for store in (bars, price, errors, due):
            store.pop(ticker, None)


def reset():
    with _lock:
        bars.clear(), price.clear(), errors.clear(), due.clear()
