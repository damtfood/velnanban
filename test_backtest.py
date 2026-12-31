import json, os, tempfile, urllib.request, urllib.error
os.environ["APPDATA"] = tempfile.mkdtemp()
import datetime as dt
import numpy as np, pandas as pd
import engine as E, backtest as T, app

def data(n, seed):
    r, out, price = np.random.default_rng(seed), [], 25000.0
    for d in pd.bdate_range("2026-03-02", periods=n):
        c = price + r.normal(0, 14, 75).cumsum() + np.sin(np.arange(75) / 9) * 60
        o = np.r_[price, c[:-1]]
        out.append(pd.DataFrame(dict(Open=o, High=np.maximum(o, c) + r.random(75) * 6, Low=np.minimum(o, c) - r.random(75) * 6, Close=c),
                                index=pd.date_range(f"{d.date()} 09:15", periods=75, freq="5min", tz=E.IST)))
        price = c[-1]
    return pd.concat(out)

h = data(40, 1)
# regression: live-il odum fast vidhi = README vidhi (setup_info)
x = E.indicators(h)
cols = [x[k].to_numpy() for k in ("Open", "High", "Low", "Close", "trend", "ma50", "ha", "rsi", "sdir", "struct", "pa")]
hits = 0
for i in range(1, len(x)):
    a, z = E.setup_info(x, i), E._setup_info_arr(*cols, i)
    assert (a[0], a[1], int(a[2])) == z, (i, a, z)
    hits += z[0] != 0
assert hits > 100
today = h.index[-1].date() + dt.timedelta(days=1)
every, running, days, skipped = T.trades_of(h, None, today)
done = every["app"]
assert all(every.values()) and len(days) == 36 and not skipped and not running
for day in days:                       # dashboard kanakkum backtest-um ondru
    dd = dt.date.fromisoformat(day)
    keep = sorted(x for x in set(h.index.date) if x <= dd)[-5:]
    b = E.indicators(h[np.isin(h.index.date, keep)])
    pos, _, _, trades, losses = E.replay(b, dd)
    mine = [t for t in done if t["day"] == day]
    assert (len(mine) + bool(pos), sum(t["pts"] < 0 for t in mine)) == (trades, losses), day
# future data paarkkavillai: paadhi naal result = muzhu naal result-in aarambam
last = h.index[-1].date()
full = {k: [t for t in v if t["day"] == str(last)] for k, v in every.items()}
for cut in range(15, 75, 6):
    part = h.iloc[:len(h) - 75 + cut]
    res = T.trades_of(part, part[part.index.date >= h.index[-375].date()], last)[0]
    for k, v in res.items():
        got = [t for t in v if t["day"] == str(last)]
        assert got == full[k][:len(got)], (k, cut)
assert T.trades_of(h.iloc[:-30], None, today)[3] == 1            # paadhi pazhaya naal serkkaadhu
s = T.stats(done, 3, days)
assert s["n"] == s["wins"] + s["losses"] == len(done) and abs(s["net"] - (s["gross"] - 3 * len(done))) < 0.2
assert T.stats([], 3, [])["n"] == 0

core = app.Core(demo=True); core.voice = lambda t: None
core.demo.now = lambda: dt.datetime(2026, 1, 6, 15, 0, tzinfo=E.IST)
core.step()
d = T.run(core, "NIFTY 50")
assert "error" not in d, d
item = core.indexes[0]
mine = [t for t in d["trades"] if t["day"] == "2026-01-06"]
assert len(mine) + bool(d["running"]) == item["trades"]           # indraiya screen-udan porutham
json.dumps(d, allow_nan=False)
assert T.run(core, "BAD")["error"] and T.run(core, "NIFTY 50", "nan")["cost"] == 3.0
srv = app.serve(core, 0)
def call(token):
    q = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}/api/backtest", json.dumps(dict(symbol="NIFTY 50", cost=2)).encode(), {"X-Token": token})
    try:
        with urllib.request.urlopen(q) as r:
            return r.status
    except urllib.error.HTTPError as ex:
        return ex.code
assert call(app.TOKEN) == 200 and call("x") == 403
assert len(d["compare"]) == 5 and T.run(core, "NIFTY 50", 2, "orb")["strategy"] == "orb"
T.keep(core.bars); T.keep(core.bars)
assert len(T.M.load_bars("NIFTY 50")) == len(core.bars["NIFTY 50"][1])
T.M.forget("NIFTY 50")
assert not len(T.M.load_bars("NIFTY 50"))
core.locked = True
assert call(app.TOKEN) == 423
srv.shutdown()
print("BACKTEST OK:", len(done), "trades,", len(days), "days")
