(() => {
const css = document.createElement("style");
css.textContent = `
#lab .lb{display:flex;justify-content:space-between;align-items:center;width:100%;margin-top:6px;padding:7px 10px;border-radius:10px;background:rgba(7,10,20,.65);border:1px solid rgba(232,193,95,.2);font-size:12.2px}
#lab .lb:hover{border-color:#e8c15f;background:rgba(232,193,95,.1)}
#lab .lb.fin{border-color:rgba(232,193,95,.55);background:rgba(232,193,95,.09)}
#lab .badge{padding:2px 8px;border-radius:99px;font-size:11px;font-weight:800;letter-spacing:.3px}
#lab .badge.call{background:rgba(34,211,138,.16);color:#22d38a}
#lab .badge.put{background:rgba(255,92,110,.16);color:#ff5c6e}
#lab .badge.wait{background:rgba(245,184,50,.15);color:#f5b832}
#labPage{position:fixed;inset:0;z-index:50;background:radial-gradient(900px 500px at 50% -10%,#1a2446,#060810 70%);overflow:auto;padding:24px;display:none}
#labPage>div{max-width:920px;margin:auto}
#labPage .lhead{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px}
#labPage .lgrid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
#labPage .lask{display:flex;gap:8px;margin-top:10px}
#labPage .lask input{flex:1}
#labPage li{margin:5px 0;font-size:12.5px}
#labPage a{color:#f0c96c;text-decoration:none}
#labPage a:hover{text-decoration:underline}
#labPage .simbar{display:inline-block;height:6px;border-radius:4px;background:linear-gradient(90deg,#c99a32,#f5d887);vertical-align:middle;margin:0 6px}
@media(max-width:800px){#labPage .lgrid{grid-template-columns:1fr}}
`;
document.head.append(css);

const el = (tag, text, cls) => { const e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; };
const NAME = { CE: "CALL (CE)", PE: "PUT (PE)", WAIT: "WAIT" };
const KIND = { CE: "call", PE: "put", WAIT: "wait" };
const getParts = () => {
  const en = window.curLang === "en";
  const base = en
    ? [["final", "Final Decision"], ["app", "App Signal"], ["past", "Historical Match"], ["news", "News"]]
    : [["final", "Final முடிவு"], ["app", "App signal"], ["past", "பழைய data"], ["news", "News"]];
  return window.fvgOn === false ? base : [...base, ["fvg", en ? "FVG / SMC" : "FVG / SMC"]];
};
const post = (url, body) => fetch(url, { method: "POST", headers: { "X-Token": TOKEN }, body: JSON.stringify(body) }).then(r => { if (!r.ok) throw r.status; return r.json(); });

const card = el("div", null, "card");
card.id = "lab";
const side = document.querySelector(".side") || document.body;
const petStage = side.querySelector(".pet-stage");
if (petStage) petStage.after(card); else side.prepend(card);

const page = el("div"); page.id = "labPage";
const wrap = el("div"), lhead = el("div", null, "lhead"), back = el("button", "← Back to Dashboard"), body = el("div");
const askCard = el("div", null, "card"), askRow = el("div", null, "lask"), q = el("input"), go = el("button", "✨ Gemini-யிடம் கேள்"), ans = el("p");
q.placeholder = "உங்க கேள்வி (eg: call edukkalama? risk enna?)"; q.maxLength = 300;
askRow.append(q, go);
askCard.append(el("b", "AI Analysis சந்தேகம்"), askRow, ans);
lhead.append(back);
wrap.append(lhead, body, askCard);
page.append(wrap);
document.body.append(page);

back.onclick = () => page.style.display = "none";
let data = null, symbol = "", drawn = "";

const askGemini = async () => {
  const en = window.curLang === "en";
  if (!q.value.trim()) return;
  ans.textContent = en ? "Thinking..." : "யோசிக்கிறேன்...";
  try { ans.textContent = (await post("/api/lab/ask", { symbol, text: q.value })).text; }
  catch { ans.textContent = en ? "No reply. Check key / internet." : "பதில் வரலடா. Key / net check பண்ணு."; }
};
go.onclick = askGemini;
q.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); askGemini(); } };

// Final / பழைய data நிலையை புரியும் மொழியில்
function explain(k, d) {
  const x = d[k], en = window.curLang === "en";
  const side = c => c === "CE" ? "CALL" : c === "PE" ? "PUT" : "WAIT";
  if (k === "final") {
    if (d.stale) return en ? "Data is old. Do not trade." : "Data பழையது. டிரேட் வேண்டாம்.";
    const votes = `App ${side(d.app.call)} · ${en ? "History" : "பழைய data"} ${side(d.past.call)}${d.past.provisional ? (en ? " (early, not counted)" : " (early, கணக்கில் இல்லை)") : ""} · News ${side(d.news.call)}`;
    if (x.call === "WAIT") return votes + (en ? ". Needs 2 on the same side and none opposite." : ". 2 ஒரே பக்கம், எதிர் பக்கம் இல்லாம வேணும்.");
    return votes + (en ? `. 2 or more agree: ${side(x.call)}.` : `. 2-க்கு மேல ஒத்துப்போகுது: ${side(x.call)}.`);
  }
  if (k === "fvg") return x.why || "";
  if (k === "past" && x.up != null) {
    const pct = Math.round(100 * x.up / x.cases);
    return en ? `Of ${x.cases} similar days, ${x.up} rose in the next 30 min (${pct}%). CALL needs 60%+, PUT 40% or less.`
      : `${x.cases} ஒத்த நாட்களில் ${x.up} நாள் அடுத்த 30 நிமிடத்தில் ஏறியது (${pct}%). 60%-க்கு மேல CALL, 40%-க்கு கீழ PUT. (2022-26 test: சுமார் 50% தான் சரி)`;
  }
  return x.why || "";
}

function detail() {
  const en = window.curLang === "en";
  back.textContent = en ? "← Back to Dashboard" : "← பின்செல்";
  go.textContent = en ? "✨ Ask Gemini" : "✨ Gemini-யிடம் கேள்";
  q.placeholder = en ? "Ask your question (eg: should I take call? risk?)" : "உங்க கேள்வி (eg: call edukkalama? risk enna?)";
  const top = el("div", null, "card");
  top.append(
    el("h1", "Market Analysis · " + data.symbol),
    el("div", `${data.session} · Data ${data.data} · ${en ? "Calc" : "கணக்கு"} ${data.time} · History ${data.days} ${en ? "days" : "நாள்"}`, "mut")
  );
  const grid = el("div", null, "lgrid");
  for (const [k, title] of getParts()) {
    const x = data[k], c = el("div", null, "card");
    c.append(el("b", title), el("div", NAME[x.call], "big " + KIND[x.call]), el("p", explain(k, data)));
    if (k === "final") {
      c.append(
        el("p", `Invalidation level: ${data.invalid ?? "—"} · ${en ? "Right so far" : "இதுவரை சரி"} ${data.accuracy.right}/${data.accuracy.total}`),
        el("div", en ? "Analysis only. Not financial advice. Never places orders." : "Analysis மட்டும். நிதி ஆலோசனை அல்ல. Order போடாது.", "mut")
      );
    }
    if (k === "fvg" && x.structure) c.append(el("p", (window.curLang === "en" ? "Market structure: " : "Market structure: ") + x.structure));
    if (x.checks) {
      const pills = el("div", null, "pills");
      for (const [n, v] of x.checks) pills.append(el("span", `${n} ${v > 0 ? "▲" : v < 0 ? "▼" : "•"}`, "pill " + (v > 0 ? "up" : v < 0 ? "dn" : "nu")));
      c.append(pills, el("p", `RSI ${x.rsi} · Support ${x.support ?? "—"} · Resistance ${x.resist ?? "—"}`, "mut"));
    }
    if (x.confidence) c.append(el("p", `Confidence: ${x.confidence}% (${x.cases} historical cases)`));
    if (x.risk) c.append(el("p", "Risk: " + x.risk, "mut"));
    const ul = el("ul");
    for (const r of x.list || []) {
      const li = el("li"), bar = el("span", null, "simbar");
      bar.style.width = Math.max(12, Math.min(70, r.similar * 0.7)) + "px";
      li.append(el("span", `${r.day}`), bar, el("span", `${r.similar}% · ${r.move >= 0 ? "+" : ""}${r.move}%`, r.move >= 0 ? "call" : "put"));
      ul.append(li);
    }
    for (const n of x.items || []) {
      const li = el("li"), a = el("a", n.title);
      if (/^https?:\/\//.test(n.link)) { a.href = n.link; a.target = "_blank"; a.rel = "noopener"; }
      li.append(a, el("span", "  " + n.time, "mut"));
      ul.append(li);
    }
    if (ul.childNodes.length) c.append(ul);
    grid.append(c);
  }
  body.replaceChildren(top, grid);
}

let lastSym = "";
async function tick() {
  try {
    const s = await (await fetch("/api/state")).json();
    window.fvgOn = s.fvg_smc !== false;
    const activeTab = typeof tab === "string" ? tab : null;
    symbol = activeTab || s.selected || (s.indexes && s.indexes[0] && s.indexes[0].name);
    if (!symbol) throw 0;
    if (data && data.symbol !== symbol) {           // பழைய stock-ன் result-ஐ காட்டாதே
      data = null; page.style.display = "none";
      card.replaceChildren(el("b", "Market Analysis · " + symbol), el("div", "Analysis...", "mut"));
    }
    const d = await post("/api/lab", { symbol });
    if (d.error) throw d.error;
    if (data && data.symbol !== d.symbol) ans.textContent = "";
    data = d;
    const key = JSON.stringify([d.symbol, d.data, d.final, d.news.call, d.news.why, d.fvg && d.fvg.call, d.stale, d.accuracy, d.invalid, window.fvgOn]);
    if (page.style.display === "block" && key !== drawn) detail();
    drawn = key;
    const head = el("b");
    head.append(el("span", "Market Analysis"), el("span", symbol, "mut"));
    const items = getParts().map(([k, title]) => {
      const b = el("button", null, "lb" + (k === "final" ? " fin" : ""));
      const left = el("span", title);
      left.style.textAlign = "left";
      const why = el("div", (d[k].provisional ? "(early) " : "") + explain(k, d), "mut");
      why.style.fontSize = "10.5px";
      left.append(why);
      b.append(left, el("span", NAME[d[k].call], "badge " + KIND[d[k].call]));
      b.onclick = () => { detail(); page.style.display = "block"; };
      return b;
    });
    card.replaceChildren(head, ...items);
  } catch (e) {
    if (e === 423) { data = null; page.style.display = "none"; }
    const waitMsg = window.curLang === "en" ? "Waiting for data / locked" : "Data காத்திருக்கு / lock-ல் உள்ளது";
    card.replaceChildren(el("b", "Market Analysis"), el("div", waitMsg, "mut"));
  } finally {
    const fast = symbol !== lastSym;
    lastSym = symbol;
    setTimeout(tick, fast ? 300 : 1500);
  }
}
tick();
})();
