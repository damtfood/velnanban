(() => {
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; };
const css = el("style", `
#btPage{position:fixed;inset:0;z-index:50;background:#070a14;overflow:auto;padding:22px;display:none}
#btPage>div{max-width:980px;margin:auto}
#btPage .bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:12px}
#btPage .stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin-bottom:12px}
#btPage .stats .card{margin:0}
#btPage .scroll{overflow:auto;max-height:340px}
#btPage table{width:100%;border-collapse:collapse;font-size:12.3px;font-variant-numeric:tabular-nums}
#btPage td,#btPage th{padding:5px 8px;text-align:right;border-bottom:1px solid rgba(232,193,95,.14);white-space:nowrap}
#btPage td:first-child,#btPage th:first-child{text-align:left}
#btOpen{font-weight:700;width:100%}`);
document.head.append(css);
const T = {
  ta: { open: "📊 Self Backtest (5 நிமிடம்)", back: "← பின்செல்", run: "▶ Run Backtest", cost: "ஒரு trade செலவு (points)", busy: "கணக்கு நடக்குது...", fail: "Backtest ஓடலடா. மறுபடி try பண்ணு.",
    note: "Dashboard பயன்படுத்தும் அதே signal விதி. Points எல்லாம் index / stock விலையில்; option premium லாப நஷ்டம் இல்லை. கடந்த result எதிர்கால லாபத்துக்கு உறுதி இல்லை.",
    few: "30-க்கும் குறைவான trade: இதை வைத்து முடிவு எடுக்க முடியாது.", loss: "செலவு கழித்தால் லாபம் இல்லை. உண்மையான பணம் போடாதே.", steady: "இரண்டு பாதியிலும் plus. ஆனாலும் உறுதி இல்லை.", uneven: "மொத்தம் plus, ஆனால் ஒரு பாதி minus. நிலையானது இல்லை." },
  en: { open: "📊 Self Backtest (5 min)", back: "← Back", run: "▶ Run Backtest", cost: "Cost per trade (points)", busy: "Calculating...", fail: "Backtest failed. Please try again.",
    note: "Same signal rules as the dashboard. All points are on the index / stock price, not option premium P&L. Past results do not guarantee future profit.",
    few: "Fewer than 30 trades: too small to draw a conclusion.", loss: "No profit after costs. Do not risk real money on this.", steady: "Positive in both halves. Still no guarantee.", uneven: "Positive overall but one half is negative. Not consistent." }
};
const L = () => T[window.curLang === "en" ? "en" : "ta"];
const openBtn = el("button", L().open); openBtn.id = "btOpen"; openBtn.type = "button";
document.getElementById("tabs").after(openBtn);
const page = el("div"), wrap = el("div"), bar = el("div", null, "bar"), body = el("div"); page.id = "btPage";
const back = el("button"), sym = el("select"), cost = el("input"), costLbl = el("span", null, "mut"), go = el("button"), pickS = el("select");
cost.type = "number"; cost.min = "0"; cost.step = "0.5"; cost.style.width = "90px";
bar.append(back, sym, pickS, costLbl, cost, go); wrap.append(bar, body); page.append(wrap); document.body.append(page);
const tone = v => v > 0 ? "call" : v < 0 ? "put" : "wait";
const signed = v => (v > 0 ? "+" : "") + v;
const table = (title, head, rows) => {
  const c = el("div", null, "card"), s = el("div", null, "scroll"), t = el("table"), h = el("tr");
  head.forEach(x => h.append(el("th", x))); t.append(h);
  for (const r of rows) { const tr = el("tr"); r.forEach(x => tr.append(Array.isArray(x) ? el("td", x[0], x[1]) : el("td", x))); t.append(tr); }
  s.append(t); c.append(el("b", title), s); return c;
};
function curve(values) {
  const NS = "http://www.w3.org/2000/svg", svg = document.createElementNS(NS, "svg"), all = [0, ...values];
  const hi = Math.max(...all), lo = Math.min(...all), Y = v => 110 - (v - lo) / (hi - lo || 1) * 100;
  svg.setAttribute("viewBox", "0 0 600 120"); svg.setAttribute("width", "100%");
  const line = (points, color, dash) => { const p = document.createElementNS(NS, "polyline"); p.setAttribute("points", points); p.setAttribute("fill", "none"); p.setAttribute("stroke", color); if (dash) p.setAttribute("stroke-dasharray", "4 4"); svg.append(p); };
  line(`0,${Y(0)} 600,${Y(0)}`, "#666e85", true);
  line(all.map((v, i) => `${i * 600 / Math.max(1, all.length - 1)},${Y(v)}`).join(" "), "#e8c15f");
  const c = el("div", null, "card"); c.append(el("b", "Net points curve"), svg); return c;
}
function show(d) {
  const s = d.summary, stats = el("div", null, "stats");
  const stat = (k, v, cls) => { const c = el("div", null, "card"); c.append(el("div", k, "mut"), el("div", v, "big " + (cls || ""))); stats.append(c); };
  stat("Trades", s.n); stat("Win / Loss", `${s.wins} / ${s.losses}`); stat("Win %", s.win + "%");
  stat("Gross points", signed(s.gross), tone(s.gross)); stat("Net points", signed(s.net), tone(s.net));
  stat("Avg / trade", signed(s.avg), tone(s.avg)); stat("Profit factor", s.pf ?? "—");
  stat("Max drawdown", s.drawdown, "put"); stat("Max loss streak", s.streak);
  const info = el("div", `${d.demo ? "DEMO data · " : ""}${d.symbol} · ${d.start} → ${d.end} · ${d.days} days` + (d.skipped ? ` · ${d.skipped} skipped (data incomplete)` : "") + (d.running ? ` · ${d.running.side > 0 ? "CALL" : "PUT"} trade running (not counted)` : ""), "mut");
  const verdict = el("div", `${L()[s.verdict]} (1st half ${signed(s.first)}, 2nd half ${signed(s.second)})`, "card " + (s.verdict === "steady" ? "call" : "wait"));
  const groups = [["reason", "Setup"], ["side", "Call / Put"], ["hour", "Entry hour"], ["score", "Strength"], ["exit", "Exit type"]]
    .map(([k, name]) => table(name, [name, "Trades", "Win %", "Net"], d[k].map(g => [g.name, g.n, g.win + "%", [signed(g.net), tone(g.net)]])));
  const grid = el("div", null, "grid2"); grid.append(...groups);
  pickS.replaceChildren(...Object.entries(d.names).map(([k, n]) => { const o = el("option", n); o.value = k; return o; }));
  pickS.value = d.strategy;
  const en = window.curLang === "en";
  const best = el("div", d.best ? (en ? `Best so far (30+ trades, both halves positive): ${d.best}` : `இதுவரை best (30+ trade, இரண்டு பாதியும் plus): ${d.best}`)
    : (en ? "No strategy has passed yet (30+ trades and both halves positive)." : "இன்னும் எந்த strategy-யும் தேறவில்லை (30+ trade, இரண்டு பாதியும் plus வேண்டும்)."), "card " + (d.best ? "call" : "wait"));
  const cmp = table("Strategy compare", ["Strategy", "Trades", "Win %", "Net", "PF", "Drawdown", "1st half", "2nd half"],
    d.compare.map(r => [r.name, r.n, r.win + "%", [signed(r.net), tone(r.net)], r.pf ?? "—", r.drawdown, [signed(r.first), tone(r.first)], [signed(r.second), tone(r.second)]]));
  const months = table("Month wise net", ["Month", ...Object.values(d.names)], d.monthly.map(([m, ...v]) => [m, ...v.map(x => [signed(x), tone(x)])]));
  body.replaceChildren(best, cmp, months, info, verdict, stats, curve(s.curve), grid,
    table("Day wise", ["Date", "Trades", "Win", "Loss", "Net"], d.daily.map(r => [r.day, r.n, r.wins, r.losses, [signed(r.net), tone(r.net)]])),
    table("All trades", ["Date", "Side", "In", "Out", "Entry", "Exit", "Reason", "Result", "Points"],
      d.trades.map(t => [t.day, t.side > 0 ? "CALL" : "PUT", t.inn, t.out, t.entry.toFixed(1), t.exit.toFixed(1), t.why, t.result, [signed(t.pts.toFixed(1)), tone(t.pts)]])),
    el("div", L().note, "mut"));
}
let job = 0;
async function run() {
  const mine = ++job;
  go.disabled = true; body.replaceChildren(el("div", L().busy, "card"));
  try {
    const r = await fetch("/api/backtest", { method: "POST", headers: { "X-Token": TOKEN }, body: JSON.stringify({ symbol: sym.value, cost: cost.value, strategy: pickS.value || "app" }) });
    if (!r.ok) throw 0;
    const d = await r.json();
    if (mine !== job) return;
    if (d.error) body.replaceChildren(el("div", d.error, "card wait"));
    else { cost.value = d.cost; show(d); }
  } catch { if (mine === job) body.replaceChildren(el("div", L().fail, "card put")); }
  finally { if (mine === job) go.disabled = false; }
}
openBtn.onclick = () => {
  const names = ["NIFTY 50", "SENSEX", ...((last && last.stocks) || [])];
  sym.replaceChildren(...names.map(n => el("option", n)));
  sym.value = names.includes(tab) ? tab : names[0];
  back.textContent = L().back; go.textContent = L().run; costLbl.textContent = L().cost;
  cost.value = ""; page.style.display = "block"; run();
};
setInterval(() => { openBtn.textContent = L().open; }, 1000);
back.onclick = () => page.style.display = "none";
go.onclick = run;
pickS.onchange = run;
sym.onchange = () => { cost.value = ""; run(); };
})();

// நீட்டான sidebar: கூடுதல் button-கள் ஒரே மடிப்புக்குள்
(() => {
  const aside = document.querySelector("aside"), tabs = document.getElementById("tabs");
  if (!aside || !tabs) return;
  const box = document.createElement("details"), head = document.createElement("summary");
  head.textContent = "⚙ கருவிகள் & பெயர்";
  head.style.cssText = "cursor:pointer;padding:9px;border:1px solid #6b5a2e;border-radius:9px;margin:8px 0;font-size:13px";
  box.append(head);
  const keep = el => el.matches(".brand,nav,#addstock,#rmstock,#stnote,#dock,.blessing,details") || /அமைப்புகள்|Settings|Guide|வழிகாட்டி/.test(el.textContent) || el.querySelector("input[type=range]");
  [...aside.children].filter(el => !keep(el)).forEach(el => box.append(el));
  tabs.after(box);
})();
