// Strict mode மற்றும் எளிய screen toggle
(() => {
  const post = d => fetch("/api/prefs", { method: "POST", headers: { "X-Token": TOKEN }, body: JSON.stringify(d) });
  const wrap = document.createElement("div");
  wrap.style.cssText = "display:flex;flex-direction:column;gap:6px;margin:8px 0";
  const state = { strict: true, simple: true };
  const button = key => {
    const b = document.createElement("button");
    b.type = "button";
    b.style.cssText = "padding:8px;border-radius:9px;border:1px solid #6b5a2e;background:#121a33;color:#fff;cursor:pointer;font-size:12px";
    b.onclick = () => { state[key] = !state[key]; draw(); post({ [key]: state[key] }); };
    wrap.append(b);
    return b;
  };
  const strict = button("strict"), simple = button("simple");
  const aside = document.querySelector("aside");
  const before = document.getElementById("addstock");
  before ? before.before(wrap) : aside.append(wrap);
  function draw() {
    strict.textContent = state.strict ? "🛡 Strict mode: ON (நாளுக்கு 1)" : "⚠ பழைய signal (loss அதிகம்)";
    simple.textContent = state.simple ? "எளிய screen · எல்லாம் காட்டு" : "எல்லாம் தெரியுது · எளிமையாக்கு";
    for (const id of ["abias", "patterns"]) {
      const card = document.getElementById(id)?.closest(".card");
      if (card) card.style.display = state.simple ? "none" : "";
    }
  }
  draw();
  setInterval(async () => {
    try {
      const s = await (await fetch("/api/state")).json();
      state.strict = s.strict; state.simple = s.simple; draw();
    } catch { }
  }, 3000);
})();
