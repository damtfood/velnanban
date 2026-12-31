// Trade box: தேர்ந்த symbol-ன் confirmed entry / exit. வலது column மேலே; எதையும் மறைக்காது.
(() => {
  const box = document.createElement("div");
  box.style.cssText = "position:sticky;top:0;z-index:6;flex:none;margin-bottom:10px";
  (document.querySelector(".side") || document.body).prepend(box);
  const line = (text, css) => { const d = document.createElement("div"); d.textContent = text; d.style.cssText = css || ""; return d; };
  const num = v => Number(v).toLocaleString("en-IN", { maximumFractionDigits: 2 });
  const panel = color => {
    const c = document.createElement("div");
    c.style.cssText = `background:#0c1224;border:2px solid ${color};border-radius:12px;padding:8px 12px;color:#fff;font-size:13px;line-height:1.55`;
    return c;
  };
  setInterval(async () => {
    let s;
    try { s = await (await fetch("/api/state")).json(); }
    catch { box.style.opacity = ".4"; return; }
    box.style.opacity = "1";
    const list = s.indexes || [];
    const name = (typeof tab === "string" && tab) || s.selected || list[0]?.name;
    const i = list.find(x => x.name === name), t = i?.trade;
    if (!name || !t || !["ENTRY", "EXIT"].includes(t.state)) {
      const c = panel("#2a3350");
      c.append(line((name || "") + " · confirmed trade இல்லை", "color:#8d97b5;font-size:11.5px"));
      box.replaceChildren(...(name ? [c] : []));
      return;
    }
    const call = t.side > 0, entry = t.state === "ENTRY";
    const color = !entry ? "#f5b832" : call ? "#22d38a" : "#ff5c6e";
    const c = panel(color);
    c.append(line(`${i.name} · ${call ? "CALL (CE)" : "PUT (PE)"}`, "font-weight:800"),
      line(entry ? "ENTRY உறுதி" + (t.at ? " · " + t.at : "") : "EXIT பண்ணு · " + t.result, `color:${color};font-weight:800;font-size:16px`),
      line("Entry: " + num(t.entry)));
    if (entry) c.append(line("Stop loss: " + num(t.sl)), line("Target (exit): " + num(t.target)));
    else c.append(line("Exit: " + num(t.exit) + ` (${t.pts >= 0 ? "+" : ""}${t.pts} pts)`));
    if (t.warn) c.append(line("⚠ " + t.warn, "color:#f5b832;font-size:11.5px"));
    c.append(line("Index / stock விலை, option premium அல்ல", "color:#8d97b5;font-size:10.5px"));
    box.replaceChildren(c);
  }, 1000);
})();
