"""App-க்குள் இருந்தே key சேமித்து connect. Key-ஐ screen-க்கு ஒருபோதும் திருப்பி அனுப்பாது."""
import base64, json
import ai, brand, startup
import angel as N
import kite as K

FIELDS = dict(gemini=("api_key",), angel=N.FIELDS, kite=("api_key", "api_secret"))


def load(kind):
    try:
        return json.loads((K.DIR / f"{kind}.json").read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def saved(kind):
    if kind == "gemini":
        return bool(ai.key())
    d = load(kind)
    return all(d.get(f) for f in FIELDS[kind])


def status():
    ok = dict(gemini=ai.state == "OK", angel=bool(N.session["jwt"]), kite=bool(K.client))
    return {k: "✅ connect ஆச்சு" if ok[k] else "💾 key இருக்கு, connect ஆகலை" if saved(k) else "✖ key இல்லை"
            for k in FIELDS}


def save(kind, values):
    """காலியாக விட்ட box-க்கு பழைய value இருக்கும். பிரச்சனை என்றால் அதன் விளக்கம்."""
    new = {f: str(values.get(f, "")).strip()[:200] for f in FIELDS[kind]}
    data = {f: new[f] or load(kind).get(f, "") for f in FIELDS[kind]}
    if kind == "angel" and new["totp_secret"]:
        s = data["totp_secret"] = new["totp_secret"].replace(" ", "").upper()
        try:
            base64.b32decode(s + "=" * (-len(s) % 8))
            assert len(s) >= 16
        except Exception:
            return "TOTP secret தப்பு. 6 இலக்க code இல்லை; QR கீழே உள்ள நீள எழுத்து (A-Z, 2-7)."
    if kind == "gemini":
        if not new["api_key"] and not ai.key():
            return "Key போடு."
    elif not all(data.values()):
        return "எல்லா box-ஐயும் நிரப்பு."
    K.DIR.mkdir(parents=True, exist_ok=True)
    if kind == "gemini":
        if new["api_key"]:
            (startup.FILE.parent / "gemini.txt").write_text(new["api_key"], encoding="utf-8")
        ai.chat("hi", "machan", [], ("calm", ""))           # உடனே test
        return "Gemini connect ஆச்சு." if ai.state == "OK" else f"Gemini: {ai.state}"
    (K.DIR / f"{kind}.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    K._cache.clear()
    if kind == "angel":
        N.session["jwt"] = N.session["fail"] = None
        K.feed.reset()
        try:
            N.login(data)                                   # ஒரே ஒரு முயற்சி (account lock ஆகாமல்)
        except Exception as ex:
            return f"Angel fail: {str(ex)[:80]}"
        return "Angel One connect ஆச்சு."
    K.client = None
    K.SESSION.unlink(missing_ok=True)
    return ""                                               # Kite: அடுத்து browser login


# Settings tab: app.py இதை page-ல் சேர்க்கும் (Data/AutoRun + AppLock + Broker + Gemini + Guide + Copyright)
PANEL = r"""
<style>#cfgbtn{width:100%;background:linear-gradient(135deg,#f5d887,#bf8e28);color:#171000;font-weight:800;border:0;border-radius:10px;padding:8px 10px;cursor:pointer}
#cfg{position:fixed;inset:0;z-index:55;background:#000c;display:flex;align-items:center;justify-content:center}#cfg[hidden],#cfg form[hidden],#cfg [data-pane][hidden]{display:none!important}
#cfg>div{width:460px;max-width:95vw;max-height:92vh;overflow:auto;background:#10172b;border:1.5px solid #e8c15f;border-radius:16px;padding:18px;box-shadow:0 20px 50px #000d}
#cfg input,#cfg select,#cfg form button{display:block;width:100%;margin-top:8px}#cfg .sw input{width:42px;margin:0 0 0 10px}
#cfg .tabs{display:flex;flex-wrap:wrap;gap:5px;margin:10px 0}#cfg .tabs button{flex:1 0 auto;padding:6px 9px;font-size:11.5px;white-space:nowrap}#cfg .on{background:linear-gradient(135deg,#f5d887,#bf8e28);border-color:#f5d887;color:#171000;font-weight:700}
#cfg .lv{display:flex;gap:6px;margin-top:8px}#cfg .lv button{flex:1}
#vbar{display:flex;flex-direction:column;gap:6px;font-size:11.5px}
#fc{color:#f0c96c;line-height:1.4;font-size:11px;min-height:0}#fc:empty{display:none}
.vrow{display:flex;align-items:center;gap:4px}
#vbar button{padding:5px 7px;font-size:11px;border-radius:8px}#vvol{flex:1;min-width:0;width:54px;padding:0;accent-color:#e8c15f}
#sbox{flex:none;border-radius:13px;padding:9px 11px;margin:8px 0 0;text-align:center;font-size:11.5px;color:#fff;line-height:1.45;border:1px solid rgba(255,255,255,.15)}#sbox div{white-space:pre-line}#sbox b{display:block;font-size:18px;letter-spacing:.4px}#sbox[hidden]{display:none}#sbox.green{background:linear-gradient(135deg,#0f8a4b,#0b6b3a)}#sbox.red{background:linear-gradient(135deg,#b4232c,#841820)}#sbox.yellow{background:linear-gradient(135deg,#f5c142,#d49818);color:#141000}#sbox.grey{background:#212840}</style>
<div id="sbox" hidden></div>
<div id="vbar"><div id="fc"></div><div class="vrow"><button type="button" id="vmute" title="Mute">🔊</button><input type="range" id="vvol" min="0" max="100"><button type="button" id="vgen" title="Voice">👨</button><button type="button" id="vlang" title="Switch Tamil / English">தமிழ்</button></div></div>
<button type="button" id="cfgbtn">⚙ Settings · v37</button>
<div id="cfg" hidden><div><div style="display:flex;justify-content:space-between;align-items:center"><b id="cfgtitle" style="color:#e8c15f;font-size:15px">Settings</b><button type="button" id="cfgx">✕</button></div>
<div class="tabs">
  <button type="button" data-tab="general" id="ct-gen">⚡ Data &amp; Auto</button>
  <button type="button" data-tab="lock" id="ct-lock">🔒 AppLock</button>
  <button type="button" data-tab="angel" id="ct-angel">Angel One</button>
  <button type="button" data-tab="kite" id="ct-kite">Kite</button>
  <button type="button" data-tab="gemini" id="ct-gem">Gemini AI</button>
  <button type="button" data-tab="guide" id="ct-guide">📘 Guide</button>
  <button type="button" data-tab="copy" id="ct-copy">© Copyright</button>
</div>
<div class="mut" id="cfgst"></div>
<div data-pane="general" hidden>
  <b id="cg-auto" style="color:#e8c15f;font-size:13px">Auto run (PC on)</b>
  <label class="sw"><span id="cg-app">App (main window)</span><input type="checkbox" id="ar-app"></label>
  <label class="sw"><span id="cg-pet">Pet only (mini buddy)</span><input type="checkbox" id="ar-pet"></label>
  <div class="mut" id="arnote"></div>
  <div style="margin-top:14px">
    <b id="cg-src" style="color:#e8c15f;font-size:13px">Data Source</b>
    <select id="src"><option value="yahoo">Free (Yahoo, delay)</option><option value="kite">Zerodha Kite (live)</option></select>
    <div class="mut" id="snote"></div>
  </div>
</div>
<form id="pwform" data-pane="lock" hidden>
  <b id="cl-title" style="color:#e8c15f;font-size:13px">AppLock Password</b>
  <input type="password" id="pwold" placeholder="Current password" autocomplete="off">
  <input type="password" id="pwnew" placeholder="New password (4+)" autocomplete="new-password">
  <div class="lv"><button id="pwsave">Enable</button><button type="button" id="pwoff">Off</button><button type="button" id="locknow">🔒 Lock Now</button></div>
  <div class="mut" id="pwnote"></div>
</form>
<form data-kind="angel" hidden><input type="password" name="api_key" placeholder="API key" autocomplete="new-password"><input type="text" name="client_code" placeholder="Client ID" autocomplete="new-password"><input type="password" name="mpin" placeholder="MPIN" autocomplete="new-password"><input type="password" name="totp_secret" placeholder="TOTP secret (QR கீழே உள்ள நீள key)" autocomplete="new-password"><div class="mut">smartapi.angelone.in. Save ஆனதை மாற்ற அந்த box மட்டும் நிரப்பு.</div><button>Save &amp; Connect</button></form><form data-kind="kite" hidden><input type="password" name="api_key" placeholder="API key" autocomplete="new-password"><input type="password" name="api_secret" placeholder="API secret" autocomplete="new-password"><div class="mut">Live data-க்கு ₹500/மாதம் plan. Redirect URL: <span id="cfgurl"></span></div><button>Save &amp; Connect</button></form><form data-kind="gemini" hidden><input type="password" name="api_key" placeholder="API key" autocomplete="new-password"><div class="mut">aistudio.google.com/api-keys</div><button>Save &amp; Connect</button></form>
<div id="cfgguide" hidden style="text-align:left;line-height:1.6;max-height:60vh;overflow:auto">
<b style="color:#f5b81f">1) Angel One API key எப்படி வாங்குறது</b>
<ol style="padding-left:18px;margin:6px 0">
<li><a href="https://smartapi.angelone.in" target="_blank" rel="noopener" style="color:#f5b81f">smartapi.angelone.in</a>-ல் உங்க Angel One trading account கொண்டு Login செய்.</li>
<li>"Create new App" → App type: <b>Trading / Market Data</b> → Create.</li>
<li>கிடைக்கும் <b>API key</b>-ஐ Angel One tab-ல் முதல் box-ல் paste செய்.</li>
<li><b>Client ID</b> = உங்க Angel login-ல் இருக்கிற Client Code (உதா: A123456).</li>
<li><b>MPIN</b> = App/Web login-ல் நீங்க போடற 4 இலக்க MPIN.</li>
<li><b>TOTP secret</b>: Angel One app-ல் Profile → My Settings → Enable TOTP → QR காட்டும்போது அதுக்கு கீழே "Manual key / Secret key" என்று ஒரு நீண்ட எழுத்து (A-Z, 2-7) இருக்கும் — அதை copy பண்ணு. (QR scan பண்ணி கிடைக்கிற 6 இலக்க code இல்ல, அந்த secret key தான் வேணும்.)</li>
<li>எல்லாம் நிரப்பி Save &amp; Connect அழுத்து. "Angel One connect ஆச்சு" என்று வந்தா ரெடி — இனி Yahoo delay இல்லாம நேரடி live data வரும்.</li>
</ol>
<b style="color:#f5b81f">2) Gemini AI key எப்படி வாங்குறது</b>
<ol style="padding-left:18px;margin:6px 0">
<li><a href="https://aistudio.google.com/api-keys" target="_blank" rel="noopener" style="color:#f5b81f">aistudio.google.com/api-keys</a>-ல் உங்க Google account-ல் Login செய்.</li>
<li>"Create API key" → புது project அல்லது இருக்கிற project தேர்ந்தெடு.</li>
<li>கிடைக்கிற key-ஐ Gemini AI tab-ல் paste செய்து Save &amp; Connect அழுத்து.</li>
<li>இது வேல் நண்பன்-ன் குரல் பேச்சு (chat), English translate, pre-open bias சொல்றதுக்கு பயன்படும். Free tier-ல் ஒரு நாளைக்கு limit முடிஞ்சா "free limit தீர்ந்தது" என்று காட்டும் — மறுநாள் தானா ரீசெட் ஆகும்.</li>
</ol>
<b style="color:#f5b81f">3) App-ஐ எப்படி use பண்றது</b>
<ol style="padding-left:18px;margin:6px 0">
<li>இடது பக்கம் symbol (RELIANCE, TCS, NIFTY...) type செய்து <b>+ Add</b> — அதிகபட்சம் 8 stock.</li>
<li>காலை 9:00 app-ஐ திற. 9:12-க்கு pre-open விலையை type செய். 9:15-ல் ஓப்பன் bias சொல்லும். 9:30 முதல் live signal வரும்.</li>
<li>Signal box-ல் Side (CALL/PUT), Entry, SL, Target, Chance % எல்லாம் தெரியும் — இது indication மட்டும், order தானா போடாது.</li>
<li>வலது பக்கம் AppLock-ல் password வச்சா window lock ஆகும்; pet mode-ல் இருந்தும் signal சொல்லிக்கிட்டே இருக்கும்.</li>
<li>App, Pet ரெண்டுக்கும் தனி on/off switch இருக்கு — Pet மட்டும் வச்சா desktop-ல சின்ன நண்பன் மாதிரி ஓடும்.</li>
<li>🔊 பக்கத்துல Volume, Mute, தமிழ்/English குரல் மாத்த முடியும்.</li>
</ol>
<b style="color:#f5b81f">4) Microsoft Store-ல போட போறீங்களா?</b>
<p class="mut">Paid license / subscription setup பத்தி முழு விளக்கம் chat-ல் கேளு — Partner Center account, MSIX packaging, Store-ன் சொந்த subscription API இதெல்லாம் step-by-step சொல்றேன். இந்த panel-ல சுருக்கமா போட முடியாத அளவுக்கு பெரிய பதில் அது.</p>
</div>
__CPR__<div class="mut" id="cfgnote" style="margin-top:8px"></div></div></div>
<script>{ const t = document.getElementById("talk"); if (t) t.parentElement.prepend(document.getElementById("sbox")); }   // right panel-ன் மேலே
const picked = () => typeof tab === "string" ? tab : null;   // screen-ல் தேர்ந்த symbol
(() => {
const el = id => document.getElementById(id), forms = [...document.querySelectorAll("#cfg form[data-kind]")], panes = [...document.querySelectorAll("#cfg [data-pane]")];
let ctab = "general", status = {};
const show = () => {
  forms.forEach(f => f.hidden = f.dataset.kind !== ctab);
  panes.forEach(p => p.hidden = p.dataset.pane !== ctab);
  el("cfgcpr").hidden = ctab !== "copy";
  el("cfgguide").hidden = ctab !== "guide";
  document.querySelectorAll("#cfg [data-tab]").forEach(b => b.classList.toggle("on", b.dataset.tab === ctab));
  el("cfgst").textContent = ["guide", "copy", "general", "lock"].includes(ctab) ? "" : (status[ctab] || "");
};
const call = async body => {
  const r = await (await post("/api/keys", body)).json();
  status = r.status; show(); return r.note;
};
el("cfgbtn").onclick = () => { el("cfg").hidden = false; el("cfgnote").textContent = ""; show(); call({}).catch(() => el("cfgnote").textContent = "App lock-ல் இருக்கு. முதல்ல திற."); };
el("cfgx").onclick = () => el("cfg").hidden = true;
document.querySelectorAll("#cfg [data-tab]").forEach(b => b.onclick = () => { ctab = b.dataset.tab; el("cfgnote").textContent = ""; show(); });
el("cfgurl").textContent = location.origin + "/kite";
forms.forEach(f => f.onsubmit = async e => {
  e.preventDefault(); el("cfgnote").textContent = "Connect பண்றேன்...";
  try { el("cfgnote").textContent = await call({kind: f.dataset.kind, values: Object.fromEntries(new FormData(f))}); f.reset(); }
  catch { el("cfgnote").textContent = "ஆகலை. App lock-ல் இருக்கா பாரு."; }
});
// Auto run, Data source & AppLock handlers (moved into Settings modal)
for (const k of ["app", "pet"]) {
  const cb = el("ar-" + k);
  if (cb) cb.onchange = async e => {
    try { el("arnote").textContent = (await (await post("/api/autorun", {key: k, on: e.target.checked})).json()).note; }
    catch { el("arnote").textContent = "Failed to update."; e.target.checked = !e.target.checked; }
  };
}
if (el("src")) el("src").onchange = async () => {
  el("snote").textContent = (await (await post("/api/source", {source: el("src").value})).json()).note;
};
if (el("pwform")) el("pwform").onsubmit = async e => {
  e.preventDefault();
  const r = await (await post("/api/password/set", {password: el("pwnew").value, old: el("pwold").value})).json();
  el("pwnote").textContent = r.note; if (r.code) { el("pwform").reset(); el("cfg").hidden = true; if (typeof showCode === "function") showCode(r.code); }
};
if (el("pwoff")) el("pwoff").onclick = async () => {
  el("pwnote").textContent = (await (await post("/api/password/remove", {old: el("pwold").value})).json()).note;
  el("pwform").reset();
};
if (el("locknow")) el("locknow").onclick = () => { el("cfg").hidden = true; post("/api/lock", {}); };
let sent = null, cur = {}, restored = false;
const dock = el("dock");
if (dock) { dock.append(el("vbar"), el("cfgbtn")); }
el("buddy")?.closest(".pet-stage")?.append(el("sbox")) || el("buddy")?.after(el("sbox"));
const pref = d => post("/api/prefs", d).catch(() => {});
el("vmute").onclick = () => pref({mute: !cur.mute});
el("vvol").onchange = () => pref({volume: +el("vvol").value, mute: false});
el("vgen").onclick = () => pref({voice_gender: cur.voice_gender === "female" ? "male" : "female"});
el("vlang").onclick = () => {
  const next = cur.lang === "en" ? "ta" : "en";
  if (typeof applyLang === "function") applyLang(next);
  pref({lang: next});
};
setInterval(async () => {
  try { cur = await (await fetch("/api/state")).json(); } catch { return; }
  if (cur.locked) return;
  if (!restored) { restored = true; if (cur.selected) tab = cur.selected; }
  if (picked() && picked() !== sent) { sent = picked(); await pref({selected: sent}); }
  el("vmute").textContent = cur.mute ? "🔇" : "🔊";
  el("vgen").textContent = cur.voice_gender === "female" ? "👩" : "👨";
  el("vlang").textContent = cur.lang === "en" ? "EN" : "தமிழ்";
  el("cfgbtn").textContent = cur.lang === "en" ? "⚙ Settings · v37" : "⚙ அமைப்புகள் · v37";
  const en = cur.lang === "en";
  if (el("cfgtitle")) el("cfgtitle").textContent = en ? "Settings" : "அமைப்புகள்";
  if (el("ct-gen")) el("ct-gen").textContent = en ? "⚡ Data & Auto" : "⚡ தரவு & Auto";
  if (el("ct-lock")) el("ct-lock").textContent = en ? "🔒 AppLock" : "🔒 ஆப் பூட்டு";
  if (el("ct-guide")) el("ct-guide").textContent = en ? "📘 Guide" : "📘 வழிகாட்டி";
  if (el("ct-copy")) el("ct-copy").textContent = en ? "© Copyright" : "© பதிப்புரிமை";
  if (el("cg-auto")) el("cg-auto").textContent = en ? "Auto run (on PC startup)" : "Auto run (PC on ஆனதும்)";
  if (el("cg-app")) el("cg-app").textContent = en ? "App (main window)" : "App (முக்கிய window)";
  if (el("cg-pet")) el("cg-pet").textContent = en ? "Pet only (desktop buddy)" : "Pet மட்டும் (சின்ன நண்பன்)";
  if (el("cg-src")) el("cg-src").textContent = en ? "Data Source" : "Data Source (தரவு மூலம்)";
  if (el("cl-title")) el("cl-title").textContent = en ? "AppLock Password" : "ஆப் பூட்டு Password";
  if (el("locknow")) el("locknow").textContent = en ? "🔒 Lock Now" : "🔒 இப்போ பூட்டு";
  if (el("ar-app")) el("ar-app").checked = !!(cur.autorun && cur.autorun.app);
  if (el("ar-pet")) el("ar-pet").checked = !!(cur.autorun && cur.autorun.pet);
  if (el("src") && document.activeElement !== el("src")) el("src").value = cur.source || "yahoo";
  if (el("pwold")) el("pwold").hidden = el("pwoff").hidden = el("locknow").hidden = !cur.haslock;
  if (el("pwsave")) el("pwsave").textContent = cur.haslock ? (en ? "Update" : "மாற்று") : (en ? "Enable" : "Enable");
  if (document.activeElement !== el("vvol")) el("vvol").value = cur.volume;
  const x = cur.box || {}, sb = el("sbox");
  sb.hidden = !x.box;
  if (x.box) {
    sb.className = x.color;
    const t = x.stats || {early:{n:0,right:0,net:0}, confirmed:{n:0,right:0,net:0}};
    const line = (n, v) => `${n} ${v.right}/${v.n} சரி, தவறு ${v.n - v.right}, நிகரம் ${v.net}`;
    sb.replaceChildren(Object.assign(document.createElement("b"), {textContent: x.box}), ...(x.side ? [
      `${x.name} · ${x.side} · வலிமை ${x.strength}/3 · ${x.points} pts (${x.pct}%) · ${x.age}s · data ${x.check}`,
      `வேகம்: ${x.momentum} · 5 நிமிட முடிவு: ${x.close} · TRADE CHANCE: ${x.chance} (${x.reason})`,
      [x.run, x.notes, x.demo ? ("⏳ " + (x.note || "Trial/Subscription")) : x.note].filter(Boolean).join(" · "),
      line("Early", t.early) + " | " + line("Confirmed", t.confirmed)]
      : [x.check]).map(v => Object.assign(document.createElement("div"), {textContent: v})));
  }
  el("fc").textContent = (cur.indexes.find(i => i.name === sent) || {}).forecast || "";
}, 500);
})();</script>
"""
PANEL = PANEL.replace("__CPR__", brand.HTML).replace("<style>", "<style>" + brand.STYLE, 1)
