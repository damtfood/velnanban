import json, os, tempfile, threading, time, urllib.request
os.environ["APPDATA"] = tempfile.mkdtemp()
import numpy as np, pandas as pd
import engine as E, mktlab as M

assert M.combine([M.box("CE", ""), M.box("CE", ""), M.box("WAIT", "")], False)["call"] == "CE"
assert M.combine([M.box("PE", ""), M.box("PE", ""), M.box("WAIT", "")], False)["call"] == "PE"
assert M.combine([M.box("CE", ""), M.box("CE", ""), M.box("PE", "")], False)["call"] == "WAIT"
assert M.combine([M.box("CE", "")] * 3, True)["call"] == "WAIT"
assert M.app_box(dict(adv=None))["call"] == "WAIT"

def days(n, step):
    out = []
    for d in pd.bdate_range("2026-01-01", periods=n):
        i = pd.date_range(f"{d.date()} 09:15", periods=75, freq="5min", tz=E.IST)
        c = 100 + np.arange(75) * step + np.sin(np.arange(75))
        out.append(pd.DataFrame(dict(Open=c, High=c + 1, Low=c - 1, Close=c), index=i))
    return pd.concat(out)

for step, want in ((.3, "CE"), (-.3, "PE")):
    h = days(41, step)
    today = h[h.index.date == h.index[-1].date()].iloc[:30]
    a = M.match(h, today)
    assert a["call"] == want and a["cases"] >= 30, a
    b = M.match(h[h.index <= today.index[-1]], today)      # future data thevai illai
    assert a == b
assert M.match(days(10, .3), days(10, .3).tail(30))["call"] == "WAIT"
M.save_bars("X", days(2, .1)); M.save_bars("X", days(2, .1))
assert len(M.load_bars("X")) == 150
assert "placeOrder" not in open("mktlab.py", encoding="utf-8").read()

t0 = time.time(); M.match(days(61, .1), days(61, .1).tail(75).iloc[:40]); took = time.time() - t0
assert took < 2, took
M.cache[("last", "NIFTY 50")] = dict(final=M.box("CE", ""), app=M.box("CE", ""), past=M.box("WAIT", ""), news=M.box("CE", ""))
M.cache[("at", "NIFTY 50")] = time.time()
assert "கால்" in M.spoken("nifty analysis sollu", "NIFTY 50")
assert M.spoken("sl enna", "NIFTY 50") is None and M.spoken("analysis", "SENSEX") is None
M.cache[("at", "NIFTY 50")] = 0
assert M.spoken("analysis", "NIFTY 50") is None
print("match seconds", round(took, 3))

# server: demo mode la endpoint, token, lock
M.headlines = lambda sym=None: ([], 3)
import app
core = app.Core(demo=True); core.step(); core.locked = False
threading.Thread(target=app.serve, args=(core, 8799), daemon=True).start()
time.sleep(1)
core.chat("nifty analysis sollu"); core.chat("sensex sl enna")
def call(token):
    req = urllib.request.Request("http://127.0.0.1:8799/api/lab", json.dumps(dict(symbol="NIFTY 50")).encode(), {"X-Token": token})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as ex:
        return ex.code, {}
code, d = call(app.TOKEN)
assert code == 200 and d["final"]["call"] in ("CE", "PE", "WAIT"), (code, d)
assert call("bad")[0] == 403
core.locked = True
assert call(app.TOKEN)[0] == 423
print("LAB OK", d["final"])
