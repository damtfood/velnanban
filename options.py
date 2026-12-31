"""Option chain (Angel மட்டும், read-only): OI, PCR, greeks, strike helper. Order function இல்லை."""
import datetime as dt, json, threading, time, urllib.request
import angel as N
import engine as E

MASTER = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
INDEX = {"NIFTY 50": ("NIFTY", "NFO", 50), "SENSEX": ("SENSEX", "BFO", 100)}
cache, busy = {}, set()
_lock = threading.Lock()


def contracts(folder, today):
    """NIFTY / SENSEX option contracts; நாளுக்கு ஒரு முறை download."""
    path = folder / "option_master.json"
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved["day"] == str(today):
            return saved["rows"]
    except Exception:
        pass
    with urllib.request.urlopen(MASTER, timeout=90) as r:
        data = json.load(r)
    names = {v[0] for v in INDEX.values()}
    rows = [dict(name=x["name"], token=str(x["token"]), strike=float(x["strike"]) / 100, lot=int(x["lotsize"]),
                 kind=x["symbol"][-2:], expiry=x["expiry"])
            for x in data if x.get("instrumenttype") == "OPTIDX" and x.get("name") in names]
    path.write_text(json.dumps(dict(day=str(today), rows=rows)), encoding="utf-8")
    return rows


def pick(rows, name, spot, today, width=10):
    """அருகிலுள்ள expiry, ATM ± width strike."""
    day = lambda s: dt.datetime.strptime(s, "%d%b%Y").date()
    mine = [r for r in rows if r["name"] == name and day(r["expiry"]) >= today]
    if not mine:
        return None, []
    expiry = min((r["expiry"] for r in mine), key=day)
    mine = [r for r in mine if r["expiry"] == expiry]
    strikes = sorted(sorted({r["strike"] for r in mine}, key=lambda s: abs(s - spot))[:2 * width + 1])
    return expiry, [r for r in mine if r["strike"] in strikes]


def summarise(chosen, quotes, greeks, spot, expiry):
    """OI, PCR, support / resistance, ATM CE / PE விவரம்."""
    table = {}
    for c in chosen:
        if q := quotes.get(c["token"]):
            g = greeks.get((c["strike"], c["kind"]), {})
            table[(c["strike"], c["kind"])] = dict(ltp=float(q.get("ltp") or 0), oi=int(q.get("opnInterest") or 0),
                                                   lot=c["lot"], **g)
    ce = {s: v["oi"] for (s, k), v in table.items() if k == "CE"}
    pe = {s: v["oi"] for (s, k), v in table.items() if k == "PE"}
    if not sum(ce.values()) or not sum(pe.values()):
        return None
    atm = min(ce, key=lambda s: abs(s - spot))
    return dict(expiry=expiry, atm=atm, pcr=round(sum(pe.values()) / sum(ce.values()), 2),
                resistance=max(ce, key=ce.get), support=max(pe, key=pe.get),
                ce=table.get((atm, "CE")), pe=table.get((atm, "PE")), time=f"{dt.datetime.now(E.IST):%H:%M:%S}",
                at=time.time())


def helper(chain, side, entry, sl, target):
    """Delta வைத்து premium stop / target (தோராயம்)."""
    opt = chain and chain["ce" if side > 0 else "pe"]
    if not opt or not opt.get("delta") or not opt["ltp"] or time.time() - chain["at"] > 180:
        return None
    delta, price = abs(opt["delta"]), opt["ltp"]
    return dict(strike=chain["atm"], kind="CE" if side > 0 else "PE", ltp=price, delta=round(delta, 2),
                theta=opt.get("theta"), lot=opt["lot"],
                sl=round(max(0.05, price - delta * abs(entry - sl)), 1), target=round(price + delta * abs(target - entry), 1))


def refresh(k, folder, label, spot):
    name, exch, _ = INDEX[label]
    today = dt.datetime.now(E.IST).date()
    N.login(k)
    expiry, chosen = pick(contracts(folder, today), name, spot, today)
    if not chosen:
        raise RuntimeError("option contract இல்லை")
    data = N.post(k, "secure/angelbroking/market/v1/quote/", {"mode": "FULL", "exchangeTokens": {exch: [c["token"] for c in chosen]}})
    quotes = {str(q["symbolToken"]): q for q in data["fetched"]}
    greeks = {}
    try:
        for g in N.post(k, "secure/angelbroking/marketData/v1/optionGreek", {"name": name, "expirydate": expiry}) or []:
            greeks[(float(g["strikePrice"]), g["optionType"])] = dict(
                delta=float(g["delta"]), theta=float(g["theta"]), iv=float(g["impliedVolatility"]))
    except Exception:
        pass                      # greeks இல்லாவிட்டாலும் OI காட்டு
    return summarise(chosen, quotes, greeks, spot, expiry)


def get(k, folder, label, spot):
    """காத்திருக்காது: கடைசி chain-ஐ கொடு, 30 விநாடிக்கு ஒருமுறை பின்னணியில் புதுப்பி."""
    if label not in INDEX or not spot:
        return None
    saved = cache.get(label)
    with _lock:
        due = (not saved or time.time() - saved[0] > 30) and label not in busy
        if due:
            busy.add(label)
    if due:
        def work():
            try:
                cache[label] = (time.time(), refresh(k, folder, label, spot), "")
            except Exception as ex:
                cache[label] = (time.time(), None, str(ex)[:60])
            finally:
                busy.discard(label)
        threading.Thread(target=work, daemon=True).start()
    return saved[1] if saved else None
