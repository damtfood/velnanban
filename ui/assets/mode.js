// Strict mode மற்றும் எளிய screen toggle
(() => {
  const post = d => fetch("/api/prefs", { method: "POST", headers: { "X-Token": TOKEN }, body: JSON.stringify(d) });
  const wrap = document.createElement("div");
  wrap.style.cssText = "display:flex;flex-direction:column;gap:6px;margin:8px 0";
  const state = { strict: true, simple: true, signal_mode: "strict", fvg_smc: true };
  const button = key => {
    const b = document.createElement("button");
    b.type = "button";
    b.style.cssText = "padding:8px;border-radius:9px;border:1px solid #6b5a2e;background:#121a33;color:#fff;cursor:pointer;font-size:12px";
    b.onclick = () => {
      if (key === "strict") state.signal_mode = { strict: "balanced", balanced: "old", old: "strict" }[state.signal_mode];
      else state[key] = !state[key];
      draw(); post(key === "strict" ? { signal_mode: state.signal_mode } : { [key]: state[key] });
    };
    wrap.append(b);
    return b;
  };
  const strict = button("strict"), simple = button("simple"), fvg = button("fvg_smc");
  const aside = document.querySelector("aside");
  const before = document.getElementById("addstock");
  before ? before.before(wrap) : aside.append(wrap);
  function draw() {
    strict.textContent = { strict: "🛡 Strict (நாளுக்கு 1)", balanced: "⚖ Balanced (நாளுக்கு 2)", old: "⚠ பழைய signal (loss அதிகம்)" }[state.signal_mode];
    simple.textContent = state.simple ? "எளிய screen · எல்லாம் காட்டு" : "எல்லாம் தெரியுது · எளிமையாக்கு";
    fvg.textContent = state.fvg_smc ? "📐 FVG/SMC analysis: ON" : "📐 FVG/SMC analysis: OFF";
    for (const id of ["abias", "patterns"]) {
      const card = document.getElementById(id)?.closest(".card");
      if (card) card.style.display = state.simple ? "none" : "";
    }
  }
  draw();
  setInterval(async () => {
    try {
      const s = await (await fetch("/api/state")).json();
      state.signal_mode = s.signal_mode || "strict"; state.simple = s.simple; state.fvg_smc = s.fvg_smc !== false; draw();
    } catch { }
  }, 3000);
})();
