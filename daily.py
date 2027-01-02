"""தினமும் compare: 15 நிமிடத்துக்கு ஒரு முறை 4 முடிவுகளையும் சேமி, 30 நிமிடம் கழித்து சரியா பார்."""
import csv

FIELDS = "date time symbol price final app past news fvg price30 move".split()
SOURCES = ("final", "app", "past", "news", "fvg")
WAIT_MIN = 30


class Daily:
    def __init__(self, folder):
        self.path = folder / "daily_calls.csv"
        try:
            with open(self.path, newline="", encoding="utf-8-sig") as f:
                self.rows = list(csv.DictReader(f))
        except OSError:
            self.rows = []
        for r in self.rows:        # பழைய CSV-ல் புது column இருக்காது
            for s in SOURCES:
                r[s] = r.get(s) or "WAIT"

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        with open(tmp, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, FIELDS)
            w.writeheader()
            w.writerows(self.rows)
        tmp.replace(self.path)

    def record(self, symbol, result, price, now):
        t = f"{now:%H:%M}"
        if now.weekday() > 4 or not "09:30" <= t <= "15:25" or not price or result.get("stale") or result.get("error"):
            return
        changed = False
        for r in self.rows:           # பழைய பதிவுகளை score செய்
            if r["symbol"] == symbol and r["date"] == f"{now:%Y-%m-%d}" and not r["price30"]:
                age = (now.hour * 60 + now.minute) - (int(r["time"][:2]) * 60 + int(r["time"][3:]))
                if WAIT_MIN <= age <= WAIT_MIN + 5:
                    r["price30"], r["move"], changed = f"{price:.2f}", f"{price - float(r['price']):.2f}", True
        slot = f"{now.hour:02d}:{now.minute // 15 * 15:02d}"
        if t <= "15:00" and not any(r["symbol"] == symbol and r["date"] == f"{now:%Y-%m-%d}"
                                    and r["time"][:3] + f"{int(r['time'][3:]) // 15 * 15:02d}" == slot for r in self.rows):
            row = dict(date=f"{now:%Y-%m-%d}", time=t, symbol=symbol, price=f"{price:.2f}", price30="", move="")
            row.update({s: (result.get(s) or {}).get("call", "WAIT") for s in SOURCES})
            for s in SOURCES:
                row.setdefault(s, "WAIT")
            self.rows.append(row)
            changed = True
        if changed:
            self.save()

    def score(self, symbol, day=None):
        """source -> [சரி, மொத்தம்]. WAIT கணக்கில் இல்லை."""
        out = {s: [0, 0] for s in SOURCES}
        for r in self.rows:
            if r["symbol"] != symbol or not r["move"] or (day and r["date"] != day):
                continue
            for s in SOURCES:
                if r[s] in ("CE", "PE"):
                    out[s][1] += 1
                    out[s][0] += float(r["move"]) * (1 if r[s] == "CE" else -1) > 0
        return out
