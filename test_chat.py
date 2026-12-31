"""கேள்விக்கு சம்பந்தமான பதில் தானா? (network / AI key வேண்டாம்)"""
import sys
import ai
import brain as B
import engine as E

sys.stdout.reconfigure(encoding="utf-8")


def card(name, **more):
    E.NAMES.setdefault(name, name)
    return dict(dict(name=name, price=100.0, title="காத்திருங்கள்", text="", levels=None, adv=None), **more)


I = [card("NIFTY 50", levels=[25480, 25450, 25540], trades=2, wins=1, losses=1), card("SBIN"), card("INFY")]
ask = lambda q, cards=I: B.data_reply(q, cards)

assert "25450" in ask("nifty sl enna")
assert "25450" in ask("niftyla entry evlo")
assert "SBIN" in ask("sbi price") and "NIFTY" not in ask("sbi price")
assert "INFY" in ask("infosys price")
assert "app-ல இல்ல" in ask("gold rate enna")
assert "app-ல இல்ல" in ask("bank nifty price")
assert "Stop loss-னா" in ask("stop loss na enna")
assert "account" in ask("en profit evlo")
assert "2 trade" in ask("nifty inniku evlo trade")
for q in ("i am irritated", "computer input", "rate this app", "call pannu", "evlo naal aachu", "why market down"):
    assert ask(q) is None, q

closed = [card("NIFTY 50", title="சந்தை மூடியுள்ளது", levels=[25380, 25300, 25500])]
assert "25300" not in ask("nifty sl enna", closed)
assert "Pivot 25380" in ask("nifty evlo", closed)
assert '"levels": null' in ai.context(closed)
assert ai._clean_voice("sollu bro, மச்சி.") == "sollu macha, மச்சா."
print("CHAT OK")

import pandas as pd
import outlook

times = pd.date_range("2026-01-05 09:15", periods=75, freq="5min", tz=E.IST).append(
    pd.date_range("2026-01-06 09:15", periods=30, freq="5min", tz=E.IST))
close = pd.Series(range(len(times)), index=times, dtype=float) + 1000      # சீராக ஏறும் market
bars = pd.DataFrame({"Open": close - 1, "High": close + 1, "Low": close - 2, "Close": close})
line = outlook.read(bars, times[-1].date())
assert "15 நிமிட போக்கு ஏற்றம்" in line and "ஒத்துப்போகிறது" in line, line
assert "அசைவு சாதாரணம்" in line and "உச்சத்துக்கு அருகில்" in line, line
assert outlook.read(bars.iloc[:20], times[19].date()) == ""
print("OUTLOOK OK")

english = B.english(B.tamil(line))
assert not any("\u0b80" <= ch <= "\u0bff" for ch in english), english
print("OUTLOOK ENGLISH OK", english)
