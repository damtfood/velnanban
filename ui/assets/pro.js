// Pro Guide card: நடப்பு candle, trend, 4 compare, risk, journal
(() => {
  const el = (tag, text, css) => { const d = document.createElement(tag); if (text != null) d.textContent = text; if (css) d.style.cssText = css; return d; };
  const send = (url, body) => fetch(url, { method: "POST", headers: { "X-Token": TOKEN }, body: JSON.stringify(body) }).then(r => { if (!r.ok) throw r.status; return r.json(); });
  const card = el("div"); card.className = "card";
  const view = el("div"), form = el("div", null, "display:flex;gap:6px;flex-wrap:wrap;margin-top:8px;font-size:12px");
  const field = (hint, key) => {
    const i = el("input", null, "width:130px;padding:6px;border-radius:8px;border:1px solid #2a3350;background:#0c1224;color:#fff");
    i.type = key === "events" ? "text" : "number"; i.min = 0; i.placeholder = hint; i.title = hint;
    i.onchange = () => send("/api/prefs", { [key]: key === "events" ? i.value : Math.round(+i.value || 0) });
    form.append(i); return i;
  };
  const capital = field("Capital ₹", "capital"), loss = field("Max loss ₹ (2%)", "max_loss"), lot = field("Lot size (qty)", "lot");
  const vixMax = field("VIX limit (0 = off)", "vix_max"), events = field("Event dates 2027-02-01,..", "events");
  card.append(view, form);
  const main = document.querySelector("main"), row = main?.querySelector(".row");
  const chart = [...document.querySelectorAll(".card")].find(c => c.textContent.includes("Live Chart"));
  if (chart) chart.after(card); else if (row) row.after(card); else (main || document.body).prepend(card);
  const color = s => /^(UP|CE)$/.test(s) ? "#22d38a" : /^(DOWN|PE)$/.test(s) ? "#ff5c6e" : "#f5b832";
  const chip = (text, c) => el("span", text, `display:inline-block;margin:3px 5px 0 0;padding:3px 9px;border-radius:20px;border:1px solid ${c};color:${c};font-size:12px`);
  async function tick() {
    try {
      const s = await (await fetch("/api/state")).json();
      const name = (typeof tab === "string" && tab) || s.selected || s.indexes?.[0]?.name;
      const p = s.indexes?.find(i => i.name === name)?.pro, en = s.lang === "en";
      let calls = null;
      try { calls = await send("/api/lab", { symbol: name }); } catch { }
      const word = { UP: en ? "Up ▲" : "ஏற்றம் ▲", DOWN: en ? "Down ▼" : "இறக்கம் ▼", SIDE: en ? "Sideways ↔" : "பக்கவாட்டு ↔" };
      const out = [el("b", "Pro Guide · " + (name || ""))];
      if (!p) out.push(el("div", en ? "Waiting for data..." : "Data எடுக்கிறேன்..."));
      else {
        out.push(el("div", en ? p.en : p.ta, "font-size:16px;font-weight:700;margin:6px 0"));
        const t = el("div");
        [["5m", p.t5], ["15m", p.t15], ["1h", p.t60]].forEach(([k, v]) => t.append(chip(k + " " + word[v], color(v))));
        t.append(chip((p.regime === "TREND" ? "Trend market" : p.regime === "SIDE" ? "Sideways market" : "Weak trend") + " · ADX " + p.adx, "#8d97b5"));
        if (p.vix) t.append(chip("VIX " + p.vix.toFixed(2), "#8d97b5"));
        out.push(t);
        const c = p.candle;
        if (c) out.push(el("div", `${en ? "Candle now" : "இப்போ candle"}: ${en ? c.en : c.ta} · body ${c.body}% · size ${c.times}x · ${c.left}s`, `margin-top:6px;color:${color(c.side)};font-size:13px`));
      }
      if (calls && calls.symbol === name) {
        const four = el("div", null, "margin-top:4px");
        (calls.fvg !== undefined ? [["Final", "final"], ["App", "app"], [en ? "History" : "பழைய data", "past"], ["News", "news"], ["FVG/SMC", "fvg"]] : [["Final", "final"], ["App", "app"], [en ? "History" : "பழைய data", "past"], ["News", "news"]]).forEach(([title, k]) => {
          const call = calls[k]?.call, label = call === "CE" ? "CALL" : call === "PE" ? "PUT" : "WAIT";
          four.append(chip(title + ": " + label, color(call)));
        });
        out.push(four);
      }
      if (p) {
        if (p.risk) out.push(el("div", `Risk: ${p.risk.lots} lot · ${en ? "about" : "சுமார்"} ₹${p.risk.loss} loss (${en ? "estimate" : "தோராயம்"})`, "margin-top:6px;font-size:13px"));
        else if (!(p.max_loss || p.capital) || !p.lot) out.push(el("div", en ? "Enter capital (or max loss) and lot size below to see lots." : "Lot கணக்குக்கு கீழே capital (அல்லது max loss), lot size போடு.", "margin-top:6px;color:#8d97b5;font-size:12px"));
        if (p.spread) out.push(el("div", p.spread + (en ? " (check premium first; max loss = net premium paid)" : " (premium பார்; max loss = கட்டிய net premium)"), "margin-top:5px;font-size:12.5px;color:#e8c15f"));
        if (document.activeElement !== capital) capital.value = p.capital || "";
        const line = (text, css) => out.push(el("div", text, "margin-top:4px;font-size:12.5px;" + (css || "")));
        const ch = p.chain, k = p.strike;
        if (ch) line(`OI (${ch.expiry}, ${ch.time}): PCR ${ch.pcr} · OI support ${ch.support} · OI resistance ${ch.resistance} · ATM ${ch.atm}: CE ₹${ch.ce?.ltp ?? "-"} / PE ₹${ch.pe?.ltp ?? "-"}`);
        if (k) line(`Strike helper: ${k.strike} ${k.kind} @ ₹${k.ltp} · delta ${k.delta} · theta ${k.theta ?? "-"} · premium SL ≈ ₹${k.sl}, target ≈ ₹${k.target} (lot ${k.lot})`, "color:#e8c15f");
        if (p.score) {
          const show = s => ["final", "app", "past", "news"].map(n => `${n} ${s[n][0]}/${s[n][1]}`).join(" · ");
          line((en ? "Correct after 30 min, today: " : "30 நிமிடத்தில் சரி, இன்று: ") + show(p.score.today), "color:#8d97b5");
          line((en ? "All saved days: " : "சேமித்த எல்லா நாளும்: ") + show(p.score.all), "color:#8d97b5");
        }
        if (document.activeElement !== vixMax) vixMax.value = p.vix_max ?? 22;
        if (document.activeElement !== events) events.value = (p.events || []).join(",");
        const j = p.journal;
        if (j) { const d = el("div", `Journal: ${j.trades} trade · ${j.wins} win · ${j.net} points`, "color:#8d97b5;font-size:12px"); d.title = j.file; out.push(d); }
        if (document.activeElement !== loss) loss.value = p.max_loss || "";
        if (document.activeElement !== lot) lot.value = p.lot || "";
      }
      view.replaceChildren(...out);
      card.style.opacity = 1;
    } catch { card.style.opacity = .4; }
    finally { setTimeout(tick, 1500); }
  }
  tick();
})();
