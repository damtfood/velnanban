"""Self backtest (5 nimidam): live dashboard-in adhe E.replay vidhi. Order illai; signal-ai maatraadhu."""
import datetime as dt, math, threading
import pandas as pd
import engine as E
import mktlab as M
import fast
import strategies as G

WINDOW = 5          # live madhiri: andha naal + mundhaiya 4 naal candle
lock = threading.Lock()


def history(core, sym):
    """(5 nimida candle-kal, live candle-kal). Live data irundhaal adhuve munnurimai."""
    ticker = core.symbols()[sym]
    entry = core.bars.get(sym)
    live = entry[1] if entry and entry[0] == ticker else None
    if core.demo:
        return live, live
    if M.cache.get(("seed", sym)) != dt.date.today():
        M.seed(sym, ticker)
    h = M.load_bars(sym)
    if live is not None and len(live):
        h = pd.concat([h, live[["Open", "High", "Low", "Close"]]])
        h = h[~h.index.duplicated(keep="last")].sort_index()
    return h, live


def trades_of(h, live, today):
    """(mudintha trade-kal, odum trade, test seidha naatkal, vittu vitta naatkal)."""
    """Ellaa strategy-um ore candle, ore entry / SL / target kanakku."""
    days = sorted(set(h.index.date))
    warm = WINDOW - 1 if len(days) > WINDOW else 1
    dates, done, tested, skipped, running = h.index.date, {k: [] for k in G.NAMES}, [], 0, {}
    for k in range(warm, len(days)):
        day = days[k]
        if live is not None and len(live) and live.index[-1].date() == day:
            win = live                      # dashboard paarkkum adhe candle-kal
        else:
            win = h[(dates >= days[max(0, k - WINDOW + 1)]) & (dates <= day)]
        own = win[win.index.date == day]
        # pazhaya naal paadhi data na serkkaadhu (poi result varum)
        if len(win) < 60 or (day < today and (len(own) < 60 or own.index[-1].time() < E.SQUARE_OFF)):
            skipped += 1
            continue
        b = E._indicators(win[["Open", "High", "Low", "Close"]])
        for key, find in G.finders(b, day).items():
            pos = E.replay(b, day, done=done[key], find=find)[0]
            if pos and day == today:
                running[key] = dict(side=pos["side"], entry=float(pos["entry"]))
        tested.append(str(day))
    return done, running, tested, skipped


def group(trades, cost, keys):
    out = {}
    for t in trades:
        for k in keys(t):
            g = out.setdefault(k, [0, 0, 0.0])
            g[0] += 1
            g[1] += t["pts"] >= 0
            g[2] += t["pts"] - cost
    return [dict(name=k, n=n, win=round(100 * w / n), net=round(p, 1)) for k, (n, w, p) in sorted(out.items())]


def stats(trades, cost, days):
    n = len(trades)
    net = [t["pts"] - cost for t in trades]
    gain, pain = sum(x for x in net if x > 0), -sum(x for x in net if x < 0)
    total = peak = dd = 0.0
    run = worst = 0
    curve = []
    for x in net:
        total += x
        peak = max(peak, total)
        dd = max(dd, peak - total)
        run = run + 1 if x < 0 else 0
        worst = max(worst, run)
        curve.append(round(total, 1))
    wins = sum(t["pts"] >= 0 for t in trades)      # dashboard kanakku: losses = pts < 0
    early = set(days[:len(days) // 2])
    first = sum(t["pts"] - cost for t in trades if t["day"] in early)
    verdict = ("few" if n < 30 else "loss" if total <= 0 else
               "steady" if first > 0 and total - first > 0 else "uneven")
    return dict(n=n, wins=wins, losses=n - wins, win=round(100 * wins / n) if n else 0,
                gross=round(sum(t["pts"] for t in trades), 1), net=round(total, 1),
                avg=round(total / n, 2) if n else 0, pf=round(gain / pain, 2) if pain else None,
                drawdown=round(dd, 1), streak=worst, curve=curve, verdict=verdict,
                first=round(first, 1), second=round(total - first, 1))


_kept = {}


def keep(bars):
    """App odum podhu ellaa symbol candle-um history.db-la serum (poga poga compare panna)."""
    for sym, (_, b, _item) in bars.items():
        if len(b) and _kept.get(sym) != b.index[-1]:
            try:
                M.save_bars(sym, b[["Open", "High", "Low", "Close"]])
                _kept[sym] = b.index[-1]
            except Exception:
                pass                    # disk / db pirachanai signal-ai nirutha koodaadhu


def run(core, sym, cost=None, strategy="app"):
    if sym not in core.symbols():
        return dict(error="Symbol illai")
    try:
        cost = float(cost)
    except (TypeError, ValueError):
        cost = math.nan
    if not (math.isfinite(cost) and 0 <= cost <= 1000):
        cost = fast.COST if sym in E.SYMBOLS else 0.0
    with lock:
        h, live = history(core, sym)
        if h is None or h.empty:
            return dict(error="Data innum varavillai. Internet paarthu, konjam kazhithu Run pannu.")
        if not core.demo and live is not None:
            keep({sym: core.bars[sym]})
        every, open_now, days, skipped = trades_of(h, live, core.now().date())
    if strategy not in G.NAMES:
        strategy = "app"
    done, running = every[strategy], open_now.get(strategy)
    compare = [dict(key=k, name=G.NAMES[k], **{x: v for x, v in stats(every[k], cost, days).items() if x != "curve"})
               for k in G.NAMES]
    compare.sort(key=lambda r: -r["net"])
    best = next((r["name"] for r in compare if r["verdict"] == "steady"), None)
    months = sorted({d[:7] for d in days})
    monthly = [[mo] + [round(sum(t["pts"] - cost for t in every[k] if t["day"].startswith(mo)), 1) for k in G.NAMES]
               for mo in months]
    if not days:
        return dict(error="Backtest-ku podhumaana data illai (kuraindhadhu 2 naal venum).")
    rows = [dict(day=d, **{k: v for k, v in stats([t for t in done if t["day"] == d], cost, [d]).items()
                           if k in ("n", "wins", "losses", "net")}) for d in days]
    return dict(symbol=sym, strategy=strategy, names=G.NAMES, compare=compare, best=best, monthly=monthly, cost=cost, demo=bool(core.demo), start=days[0], end=days[-1], days=len(days),
                skipped=skipped, running=running, summary=stats(done, cost, days), daily=rows[::-1],
                trades=done[::-1],
                reason=group(done, cost, lambda t: t["why"].split(" + ")),
                side=group(done, cost, lambda t: ["CALL" if t["side"] == 1 else "PUT"]),
                hour=group(done, cost, lambda t: [t["inn"][:2] + ":00"]),
                score=group(done, cost, lambda t: [f"{t['score']}/6"]),
                exit=group(done, cost, lambda t: [t["result"]]))
