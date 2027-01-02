// Timeframe, F11, Guide, மயில் animation, funny alert
(() => {
  const el = (tag, text, css) => { const d = document.createElement(tag); if (text != null) d.textContent = text; if (css) d.style.cssText = css; return d; };
  const post = (url, body) => fetch(url, { method: "POST", headers: { "X-Token": TOKEN }, body: JSON.stringify(body || {}) });
  const btn = "padding:5px 10px;border-radius:8px;border:1px solid #6b5a2e;background:#121a33;color:#fff;cursor:pointer;font-size:12px";

  // 1. timeframe
  const bar = el("div", null, "display:flex;gap:6px;flex-wrap:wrap;margin:6px 0");
  const frames = [[1, "1m"], [3, "3m"], [5, "5m"], [15, "15m"], [30, "30m"], [60, "1h"], [1440, "1D"]];
  const buttons = frames.map(([tf, name]) => { const b = el("button", name, btn); b.type = "button"; b.onclick = () => post("/api/prefs", { tf }); bar.append(b); return [tf, b]; });
  const chart = [...document.querySelectorAll(".card")].find(c => c.textContent.includes("Live Chart"));
  if (chart) chart.prepend(bar);

  // 2. F11
  addEventListener("keydown", e => { if (e.key === "F11") { e.preventDefault(); post("/api/fullscreen"); } });

  // 3. Guide
  const guide = [
    ["API key எடுக்க", "Angel One: https://smartapi.angelone.in\nGemini: https://aistudio.google.com/api-keys\nZerodha Kite: https://developers.kite.trade"],
    ["1. முதல் setup", "அமைப்புகள் → Angel One: API key, Client code, MPIN, TOTP secret போடு. இல்லையென்றால் Yahoo (delay) data; அதை வைத்து trade எடுக்காதே."],
    ["2. Gemini AI", "App-ல் key இருந்தால் தானாக வேலை செய்யும். சொந்த key: அமைப்புகள் → Gemini (aistudio.google.com-ல் எடு)."],
    ["3. Stock சேர்", "Symbol (எ.கா. TCS) எழுதி NSE / BSE தேர்ந்து + Add Stock. NIFTY, SENSEX தவிர அதிகபட்சம் 8 stock. Limit முடிந்தால் ஒன்றை Remove செய்து புதியது சேர்."],
    ["4. Signal mode", "Strict (நாளுக்கு 1), Balanced (நாளுக்கு 2), பழைய signal. Button அழுத்தினால் மாறும். பல நாள் trade வராமல் இருக்கலாம்."],
    ["5. Trade box", "CALL/PUT, Entry, Stop loss, Target index விலையில். Order app போடாது; broker-ல் நீயே போடு, stop loss கண்டிப்பாக."],
    ["6. Timeframe", "Chart மேலே 1m - 1D. 5m தவிர மற்றவை trend தகவல் மட்டும்; signal எப்போதும் 5m. மாற்றிய பிறகு சில விநாடி காத்திரு."],
    ["Night mode, மொழி", "🌙 button: கண்ணுக்கு இதமான மங்கிய வெளிச்சம். தமிழ் / English button: பேச்சு மொழி மாறும்."],
    ["7. Risk", "Capital, lot size போட்டால் lot எண்ணிக்கை சொல்லும். VIX limit, Event date போட்டால் புது trade தடுக்கும்."],
    ["8. Pet, Auto run, Full screen", "Pet-ஐ right click → மூடு. Auto run அமைப்புகளில். F11 full screen on / off."],
    ["முக்கியம்", "இது அறிகுறி மட்டும்; நிதி ஆலோசனை அல்ல. லாபம் உறுதி இல்லை. முதலில் paper trade செய்."],
  ];
  const linked = t => {
    const d = el("div", null, "max-width:700px;line-height:1.7;white-space:pre-line");
    t.split(/(https:\/\/\S+)/).forEach(x => {
      if (!x.startsWith("https://")) return d.append(x);
      const a = el("a", x, "color:#7fc4ff"); a.href = x; a.target = "_blank"; a.rel = "noopener"; d.append(a);
    });
    return d;
  };
  const page = el("div", null, "display:none;position:fixed;inset:0;z-index:80;overflow:auto;background:#070a14f5;color:#fff;padding:24px");
  const close = el("button", "← மூடு", btn); close.onclick = () => page.style.display = "none";
  page.append(close, el("h2", "📖 வேல் நண்பன் Guide"));
  guide.forEach(([h, t]) => page.append(el("h3", h, "color:#e8c15f;margin:14px 0 4px"), linked(t)));
  document.body.append(page);
  const open = el("button", "📖 Guide", btn + ";margin:6px 0;width:100%"); open.type = "button"; open.onclick = () => page.style.display = "block";
  document.querySelector("aside")?.append(open);

  // Night mode
  let night = false;
  const moon = el("button", "🌙 Night mode: OFF", btn + ";margin:6px 0;width:100%"); moon.type = "button";
  const paint = on => { night = !!on; document.documentElement.style.filter = night ? "brightness(.75) sepia(.25)" : ""; moon.textContent = "🌙 Night mode: " + (night ? "ON" : "OFF"); };
  moon.onclick = () => { paint(!night); post("/api/prefs", { night }); };
  document.querySelector("aside")?.append(moon);

  // உங்கள் பெயர்
  const names = [["name", "உங்க பெயர் (தமிழ்)"], ["name_en", "Your name (English)"]].map(([k, label]) => {
    const i = el("input", null, "width:100%;margin:4px 0;padding:8px;box-sizing:border-box");
    i.placeholder = label; i.maxLength = 30;
    i.onchange = () => post("/api/prefs", { [k]: i.value });
    document.querySelector("aside")?.append(i);
    return [k === "name" ? "user" : k, i];
  });
  const showNames = s => names.forEach(([k, i]) => { if (document.activeElement !== i) i.value = s[k] === "டேய்" ? "" : s[k] || ""; });

  // 4. மயில் மீது முருகன், வேலுடன்
  const style = el("style");
  style.textContent = "@keyframes vfly{0%{transform:translate(-260px,0)}25%{transform:translate(25vw,-50px)}50%{transform:translate(50vw,10px)}75%{transform:translate(75vw,-40px)}100%{transform:translate(110vw,-10px)}}@keyframes vflap{50%{transform:rotate(-9deg) scaleY(.88)}}@keyframes vpop{0%{transform:scale(.3) rotate(-8deg)}70%{transform:scale(1.08) rotate(3deg)}100%{transform:scale(1)}}";
  document.head.append(style);
  const feathers = [-70, -50, -30, -10, 10].map(a => `<g transform="rotate(${a} 110 105)"><path d="M110 105Q60 95 30 105Q60 118 110 105" fill="#0f8f6a"/><circle cx="40" cy="105" r="8" fill="#e8b93a"/><circle cx="40" cy="105" r="4" fill="#1b3fa0"/></g>`).join("");
  const art = `<svg viewBox="0 0 240 180" width="220" height="165"><g style="animation:vflap .5s infinite;transform-origin:110px 105px">${feathers}</g>
    <ellipse cx="125" cy="115" rx="34" ry="20" fill="#1552b8"/><path d="M148 112Q175 95 170 65" stroke="#1552b8" stroke-width="13" fill="none" stroke-linecap="round"/><circle cx="171" cy="62" r="9" fill="#1552b8"/><path d="M179 62l14 4-14 4z" fill="#e8b93a"/><circle cx="174" cy="60" r="2" fill="#fff"/><path d="M168 53l-4-12M172 52l1-13M175 54l7-11" stroke="#2fd0a0" stroke-width="2"/>
    <path d="M108 100q14-30 28 0z" fill="#d9272e"/><circle cx="122" cy="68" r="11" fill="#f2b98a"/><path d="M110 60l5-15 7 8 7-8 5 15z" fill="#f5c542"/><circle cx="118" cy="68" r="1.5"/><circle cx="126" cy="68" r="1.5"/><path d="M117 73q5 4 10 0" stroke="#7a2a1a" fill="none"/>
    <path d="M146 112L146 28" stroke="#c98d1c" stroke-width="4"/><path d="M146 6q14 18 0 30q-14-12 0-30z" fill="#ffd45a" stroke="#fff3bd"/></svg>`;
  function fly() {
    const d = el("div", null, "position:fixed;left:0;top:18vh;z-index:70;pointer-events:none;animation:vfly 6s linear forwards");
    d.innerHTML = art; document.body.append(d); setTimeout(() => d.remove(), 6100);
  }
  function toast(text) {
    const d = el("div", text, "position:fixed;left:50%;top:14px;margin-left:-180px;width:360px;z-index:75;text-align:center;background:#121a33;border:2px solid #e8c15f;border-radius:16px;padding:12px;color:#fff;font-weight:700;animation:vpop .5s");
    document.body.append(d); setTimeout(() => d.remove(), 6000);
  }
  const funny = {
    ENTRY: ["🦚 மச்சா! மயில் கிளம்பிடுச்சு, entry உறுதி. Stop loss போட மறந்தா வேல் குத்தும்! 😄", "🚀 Setup வந்தாச்சு! Seat belt = stop loss, கட்டிக்கோ!"],
    WIN: ["🎉 வெற்றி வேல்! இன்னைக்கு பஜ்ஜி உன் செலவு 😋", "🏆 கலக்கிட்ட மச்சா! பேராசைப் படாம போய் tea குடி ☕"],
    LOSS: ["😅 Stop loss அடிச்சது. Capital பத்திரம்; பழிவாங்க ஓடாதே!", "🧘 ஒரு loss தான் மச்சா. தண்ணி குடி, அடுத்த நாள் இருக்கு."],
  };
  const seen = new Set(); let first = true;
  async function watch() {
    try {
      const s = await (await fetch("/api/state")).json();
      paint(s.night);
      showNames(s);
      buttons.forEach(([tf, b]) => b.style.borderColor = tf === s.tf ? "#22d38a" : "#6b5a2e");
      for (const i of s.indexes || []) {
        const t = i.trade; if (!t) continue;
        const key = i.name + t.state + t.entry;
        if (seen.has(key)) continue;
        seen.add(key);
        if (first) continue;
        const list = funny[t.state === "ENTRY" ? "ENTRY" : t.pts > 0 ? "WIN" : "LOSS"];
        toast(i.name + " · " + list[Math.floor(Math.random() * list.length)]);
        if (t.state === "ENTRY" || t.pts > 0) fly();
      }
      first = false;
    } catch { }
    setTimeout(watch, 1500);
  }
  fly(); watch(); setInterval(fly, 10 * 60 * 1000);
})();
