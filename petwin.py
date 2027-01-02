"""Desktop pet: Windows transparent window. மயிலுடன் முருகன் (ui/assets/pet), குரல் bubble, wave."""
import ctypes, glob, math, os, random, threading, time


QUIPS_TA = (
    "வெற்றி வேல்! ✨",
    "முருகன் துணை!",
    "பொறுமையா இரு!",
    "SL மறக்காதே!",
    "நல்ல chance வரும்!",
    "தண்ணி குடிச்சியா?",
)
QUIPS_EN = (
    "Vetri Vel! ✨",
    "Murugan is with you!",
    "Stay patient!",
    "Never skip SL!",
    "Clean setup coming!",
    "Drink some water!",
)


def paint_layered(hwnd, hbmp, w, h):
    """Per-pixel alpha: ஓரங்கள் தெளிவாக, நிழல் மென்மையாக."""
    from ctypes import wintypes as wt
    u, gdi = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    u.GetDC.restype = gdi.CreateCompatibleDC.restype = gdi.SelectObject.restype = ctypes.c_void_p
    u.GetDC.argtypes = [ctypes.c_void_p]
    u.ReleaseDC.argtypes = [ctypes.c_void_p] * 2
    gdi.CreateCompatibleDC.argtypes = gdi.DeleteDC.argtypes = gdi.DeleteObject.argtypes = [ctypes.c_void_p]
    gdi.SelectObject.argtypes = [ctypes.c_void_p] * 2
    u.GetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int]
    u.SetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int, wt.LONG]
    u.UpdateLayeredWindow.argtypes = [ctypes.c_void_p] * 6 + [wt.DWORD, ctypes.c_void_p, wt.DWORD]
    ex = u.GetWindowLongW(hwnd, -20)
    if not ex & 0x80000:
        u.SetWindowLongW(hwnd, -20, ex | 0x80000)   # WS_EX_LAYERED
    screen = u.GetDC(None)
    mem = gdi.CreateCompatibleDC(screen)
    old = gdi.SelectObject(mem, hbmp)
    size, origin = wt.SIZE(w, h), wt.POINT(0, 0)
    blend = (ctypes.c_ubyte * 4)(0, 0, 255, 1)       # AC_SRC_OVER, AC_SRC_ALPHA
    u.UpdateLayeredWindow(hwnd, screen, None, ctypes.byref(size), mem, ctypes.byref(origin), 0, ctypes.byref(blend), 2)
    gdi.SelectObject(mem, old)
    gdi.DeleteObject(hbmp)
    gdi.DeleteDC(mem)
    u.ReleaseDC(None, screen)


def create(core, on_open, on_touch):
    """GUI thread-ல் அழைக்க வேண்டும். visible(True/False) function திருப்பித் தரும்."""
    import clr
    clr.AddReference("System.Drawing")
    clr.AddReference("System.Windows.Forms")
    from System import Action
    from System.Media import SystemSounds
    from System.Drawing import (Bitmap, Color, Font, FontStyle, Graphics, GraphicsUnit, Pen, Point,
                                RectangleF, Size, SolidBrush, StringAlignment, StringFormat, StringTrimming)
    from System.Drawing.Drawing2D import GraphicsPath, InterpolationMode, SmoothingMode
    from System.Drawing.Text import TextRenderingHint
    from System.Windows.Forms import (CloseReason, ContextMenuStrip, ToolStripMenuItem, Cursor, Form, FormBorderStyle,
                                      FormStartPosition, MouseButtons, Screen, Timer)

    rgb = lambda h, a=255: Color.FromArgb(a, int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    key = rgb("010203")
    form = Form()
    probe = form.CreateGraphics()
    dpi = probe.DpiX / 96.0
    k = dpi * core.cfg.get("pet_size", 1.0)
    probe.Dispose()
    lw, lh = 300.0, 330.0
    w, h = int(lw * k), int(lh * k)
    form.Text = "Vel Nanban Pet"
    form.FormBorderStyle = getattr(FormBorderStyle, "None")
    form.ShowInTaskbar, form.TopMost = False, True
    form.StartPosition = FormStartPosition.Manual
    form.ClientSize = Size(w, h)
    area = Screen.PrimaryScreen.WorkingArea
    form.Location = Point(area.Right - w - int(14 * k), area.Bottom - h - int(10 * k))
    saved = core.cfg.get("pet_pos")          # கடைசியா இழுத்து வச்ச இடம்
    if saved and area.Left <= saved[0] <= area.Right - w and area.Top <= saved[1] <= area.Bottom - h:
        form.Location = Point(int(saved[0]), int(saved[1]))

    font = Font("Nirmala UI", 11.5, FontStyle.Regular, GraphicsUnit.Pixel)
    qfont = Font("Nirmala UI", 10.5, FontStyle.Bold, GraphicsUnit.Pixel)
    fmt = StringFormat()
    fmt.Alignment = fmt.LineAlignment = StringAlignment.Center
    fmt.Trimming = StringTrimming.EllipsisWord

    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui", "assets", "pet")
    pics = {n: Bitmap(os.path.join(base, n + ".png"))
            for n in ("standing_beside", "riding_perched", "flying_up")}
    blink = Bitmap(os.path.join(base, "standing_blink.png"))
    # video frames இருந்தால் (pet/<pose>/frame_001.png ...) still படத்துக்கு பதில் அவை ஓடும்
    clips = {n: [Bitmap(f) for f in sorted(glob.glob(os.path.join(base, n, "frame_*.png")))]
             for n in (*pics, "dismount")}

    B = {
        "bub": SolidBrush(rgb("10172b")),
        "pill": SolidBrush(rgb("0d1220")),
        "txt": SolidBrush(rgb("f7f2e4")),
        "gold_txt": SolidBrush(rgb("f0c96c")),
        "halo": SolidBrush(rgb("f5be42", 48)),
        "halo2": SolidBrush(rgb("fff6c4", 82)),
        "halo_alert": SolidBrush(rgb("38e8a2", 62)),
        "crimson": SolidBrush(rgb("c91a2e")),
        "emerald": SolidBrush(rgb("18b888")),
        "gold": SolidBrush(rgb("f5c242")),
        "gold_hi": SolidBrush(rgb("fff9d6")),
        "feather": SolidBrush(rgb("119c70")),
        "fblue": SolidBrush(rgb("174bb8")),
        "fnavy": SolidBrush(rgb("091536")),
        "spark": SolidBrush(rgb("fffce0")),
        "wave": SolidBrush(rgb("f5c84e")),
        "wave_listen": SolidBrush(rgb("22d38a")),
        "badge_bg": SolidBrush(rgb("10172b")),
        "white": SolidBrush(Color.White),
    }
    P = {
        "bub": Pen(rgb("e8c15f"), 1.8),
        "gold_dk": Pen(rgb("7a4904"), 1.2),
        "spine": Pen(rgb("fff9d6", 200), 1.4),
        "white": Pen(Color.White, 2.0),
        "ray": Pen(rgb("ffe794", 125), 1.6),
        "halo_ring": Pen(rgb("ffd970", 145), 1.3),
    }

    st = dict(id=None, since=0.0, text="", mood="love", drag=None,
              act="bless", act_until=0.0, next_act=time.time() + 3.0,
              quip="", land=time.time(), quip_until=0.0, quip_idx=0, sparks=[])

    def add_sparks(n=5):
        now = time.time()
        for _ in range(n):
            st["sparks"].append([
                random.uniform(90.0, 210.0),
                random.uniform(150.0, 270.0),
                random.uniform(-14.0, 14.0),
                random.uniform(-34.0, -16.0),
                now,
                random.uniform(0.9, 1.5),
            ])
        if len(st["sparks"]) > 18:
            st["sparks"] = st["sparks"][-18:]

    def rounded_rect(g, x, y, rw, rh, r, brush, pen):
        path = GraphicsPath()
        d = r * 2.0
        path.AddArc(x, y, d, d, 180.0, 90.0)
        path.AddArc(x + rw - d, y, d, d, 270.0, 90.0)
        path.AddArc(x + rw - d, y + rh - d, d, d, 0.0, 90.0)
        path.AddArc(x, y + rh - d, d, d, 90.0, 90.0)
        path.CloseFigure()
        if brush is not None:
            g.FillPath(brush, path)
        if pen is not None:
            g.DrawPath(pen, path)
        path.Dispose()

    def oval(g, brush, x, y, rx, ry):
        g.FillEllipse(brush, float(x - rx), float(y - ry), float(rx * 2), float(ry * 2))

    def choose_act(now, mood):
        pools = {
            "love": ("bless", "gleam", "sway", "spin"),
            "happy": ("bless", "spin", "gleam"),
            "alert": ("velPulse", "gleam"),
            "angry": ("shake", "velPulse"),
            "calm": ("gleam", "sway", "spin", "bless"),
            "sad": ("bob", "bless"),
            "sleep": ("bob",),
        }
        a = random.choice(pools.get(mood, ("gleam", "sway", "bless")))
        st["act"] = a
        st["act_until"] = now + 2.0
        st["next_act"] = now + random.uniform(3.0, 5.2)
        if a in ("bless", "velPulse", "spin", "gleam"):
            add_sparks(5)

    def with_name(line):
        name = core.cfg.get("name_en" if core.cfg.get("lang") == "en" else "name", "")
        return f"{name}, {line}" if name and name != "டேய்" else line

    def due_reminders():
        items = core.cfg.get("reminders", [])
        due = [r for r in items if r[0] <= time.time()]
        if not due:
            return
        core.setting("reminders", [r for r in items if r not in due])

        def speak():
            for _, what in due:
                core.say("alert", "⏰ " + what, True)
            core.flush()

        threading.Thread(target=speak, daemon=True).start()

    def render(*_):
        due_reminders()
        if not form.Visible:
            return
        now = time.time()
        talk = now < float(core.talk or 0)
        snap = core.snapshot()
        msg = snap["msg"]
        listening = snap.get("ear") == "listen"
        if msg["id"] != st["id"]:
            st.update(id=msg["id"], since=now, text=msg["text"], mood=msg.get("mood") or "love")
            if st["mood"] in ("alert", "happy", "love"):
                st["act"], st["act_until"] = "bless", now + 2.0
                add_sparks(6)
            if st["mood"] in ("alert", "angry") and core.cfg.get("mute_until", 0) < now:
                SystemSounds.Asterisk.Play()          # சிறப்பு alert ஒலி

        if now >= st["next_act"]:
            choose_act(now, st["mood"])
        act = st["act"] if now < st["act_until"] else "bob"

        age, n = now - st["since"], len(st["text"])
        show_bub = age < 6.5 + n * 0.085
        show_quip = (not show_bub) and now < st["quip_until"]

        bmp = Bitmap(w, h)
        g = Graphics.FromImage(bmp)
        g.Clear(Color.Transparent)
        g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit
        g.SmoothingMode = SmoothingMode.AntiAlias
        g.ScaleTransform(float(k), float(k))

        if show_bub and st["text"]:
            rounded_rect(g, 48.0, 6.0, 204.0, 88.0, 14.0, B["bub"], P["bub"])
            g.DrawString(st["text"], font, B["txt"], RectangleF(56.0, 11.0, 188.0, 78.0), fmt)
        elif show_quip and st["quip"]:
            rounded_rect(g, 40.0, 68.0, 220.0, 25.0, 12.0, B["pill"], P["bub"])
            g.DrawString(st["quip"], qfont, B["gold_txt"], RectangleF(44.0, 70.0, 212.0, 21.0), fmt)

        # மனநிலைக்கு ஏற்ற pose: alert/happy = பறக்கும், சில நேரம் சவாரி, இல்லையேல் அருகில் நிற்கும்
        # message வரும்போது: நின்று பேசுவார். இல்லையேல் சும்மா நிற்பார். பறப்பது app திறக்கும்போது மட்டும்.
        speaking = talk or (show_bub and age < 1.5 + n * 0.07)
        if show_bub or talk:
            st["land"] = 0.0
        quip_end = st["quip_until"]
        t = now - st["land"]
        dx = dy = 0.0
        hop = -9.0 * abs(math.sin(now * 5.0)) if show_bub and st["mood"] == "happy" else 0.0
        if t < 2.2:                     # பறந்து மெதுவா இறங்குதல்
            left = (1.0 - t / 2.2) ** 3
            name, dy, dx = "flying_up", -95.0 * left, 45.0 * left
        elif clips["dismount"] and t < 2.2 + len(clips["dismount"]) / 12.0:
            name = "dismount"           # மயிலில் இருந்து இறங்குதல் (video)
        else:
            name = "standing_beside"
            dx = 3.0 * math.sin(now * 30.0) if show_bub and st["mood"] == "angry" and age < 1.5 else 0.0
            dy = hop
        if name == "dismount":
            pic = clips[name][min(int((t - 2.2) * 12), len(clips[name]) - 1)]
        elif name == "standing_beside" and len(clips[name]) >= 40:
            # video frames: 0-11 = அமைதி, 14-39 = வாய் அசைத்து கை காட்டிப் பேசுதல்
            lo, hi = (14, 39) if speaking else (0, 11)
            span = hi - lo
            i = int(now * 12) % (2 * span)
            pic = clips[name][lo + (i if i <= span else 2 * span - i)]
        else:
            pic = clips[name][int(now * 12) % len(clips[name])] if clips[name] else pics[name]
        if name == "standing_beside" and not clips[name] and now % 3.7 < 0.17:
            pic = blink                 # கண் சிமிட்டல்
        fit = min(284.0 / pic.Width, 200.0 / pic.Height)
        pw, ph = pic.Width * fit, pic.Height * fit
        breath = 1.0 if clips[name] else 1.0 + 0.012 * math.sin(now * 2.4)       # மூச்சு: கால் தரையில், உடல் லேசா உயரும்
        tilt = 0.0 if name != "flying_up" else 3.0 * math.sin(now * 2.5)
        g.InterpolationMode = InterpolationMode.HighQualityBicubic
        before = g.Save()
        g.TranslateTransform(float(150.0 + dx), float(304.0 + dy))
        g.RotateTransform(float(tilt))
        g.DrawImage(pic, RectangleF(float(-pw / 2), float(-ph * breath), float(pw), float(ph * breath)))
        g.Restore(before)

        # Mini animated voice waveform bar under Vel when speaking or listening
        g.ResetTransform()
        g.ScaleTransform(float(k), float(k))
        if talk or listening:
            rounded_rect(g, 122.0, 308.0, 56.0, 18.0, 9.0, B["badge_bg"], P["bub"])
            wb = B["wave_listen"] if (listening and not talk) else B["wave"]
            for i in range(5):
                bh = 4.0 + 9.0 * abs(math.sin(now * 10.5 + i * 1.15))
                bx = 133.0 + i * 8.0
                g.FillRectangle(wb, bx, 317.0 - bh / 2.0, 3.6, bh)

        # special alert: pet சுற்றி துடிக்கும் தங்க வளையம் (box notification-க்கு பதில்)
        if show_bub and st["mood"] in ("alert", "angry") and age < 5.0:
            for ring in range(3):
                phase = (now * 1.4 + ring / 3.0) % 1.0
                size = 90.0 + 190.0 * phase
                pen = Pen(rgb("ffd24a", int(230 * (1.0 - phase))), 4.0)
                g.DrawEllipse(pen, float(150.0 - size / 2), float(304.0 - size * 0.16), float(size), float(size * 0.16))
                pen.Dispose()
        # உணர்ச்சி குறி: செய்தியின் மனநிலை / இரவில் தூக்கம்
        feel = {"alert": "❗", "happy": "🎉", "angry": "😟", "love": "💛"}.get(st["mood"], "") if show_bub else ""
        if not show_bub and not talk and (time.localtime().tm_hour >= 22 or time.localtime().tm_hour < 6):
            feel = "💤"
        if now < quip_end:
            feel = "💛"
        if feel:
            g.DrawString(feel, qfont, B["gold"], 262.0, float(112.0 + 5.0 * math.sin(now * 4.0)))
        g.Dispose()
        paint_layered(form.Handle.ToInt64(), bmp.GetHbitmap(Color.FromArgb(0)).ToInt64(), w, h)
        bmp.Dispose()

    core.pet_visible = lambda: form.Visible
    menu = ContextMenuStrip()

    # Reminder: app ஓடிக்கொண்டிருக்கும் வரை; restart ஆனாலும் நினைவில் இருக்கும்
    remind = ToolStripMenuItem("⏰ Reminder")

    def add_reminder(minutes, what):
        core.setting("reminders", core.cfg.get("reminders", []) + [[time.time() + minutes * 60, what]])
        st.update(quip=f"⏰ {minutes} நிமிடத்தில் சொல்றேன்", quip_until=time.time() + 3.0)

    for label, minutes, what in (("5 நிமிடம்", 5, "நீ வச்ச 5 நிமிடம் ஆச்சு!"),
                                 ("15 நிமிடம்", 15, "நீ வச்ச 15 நிமிடம் ஆச்சு!"),
                                 ("1 மணி நேரம்", 60, "நீ வச்ச ஒரு மணி நேரம் ஆச்சு!"),
                                 ("💧 தண்ணி (30 நிமிடம்)", 30, "தண்ணி குடி!"),
                                 ("👀 கண் ஓய்வு (20 நிமிடம்)", 20, "கண்ணுக்கு ஓய்வு குடு!")):
        remind.DropDownItems.Add(label).Click += lambda *_, m=minutes, w=what: add_reminder(m, w)
    remind.DropDownItems.Add("எல்லா reminder-ம் ரத்து").Click += lambda *_: core.setting("reminders", [])
    menu.Items.Add(remind)
    def set_size(size):
        nonlocal k, w, h
        core.setting("pet_size", size)
        k = dpi * size
        w, h = int(lw * k), int(lh * k)
        form.ClientSize = Size(w, h)
        area = Screen.PrimaryScreen.WorkingArea      # பெரிதாக்கினால் திரைக்கு வெளியே போகக்கூடாது
        form.Location = Point(min(form.Location.X, area.Right - w), min(form.Location.Y, area.Bottom - h))

    sizes = ToolStripMenuItem("📏 Size")
    for label, value in (("சின்னது", 0.7), ("நடுத்தரம்", 1.0), ("பெரியது", 1.3)):
        sizes.DropDownItems.Add(label).Click += lambda *_, v=value: set_size(v)
    menu.Items.Add(sizes)

    def mute(minutes):
        core.setting("mute_until", time.time() + minutes * 60 if minutes else 0)
        st.update(quip="🔕 1 மணி நேரம் அமைதி" if minutes else "🔔 சத்தம் வந்தாச்சு", quip_until=time.time() + 3.0)

    menu.Items.Add("🔕 Focus: 1 மணி நேரம் அமைதி").Click += lambda *_: mute(60)
    menu.Items.Add("🔔 அமைதி ரத்து").Click += lambda *_: mute(0)

    def custom_reminder(*_):
        clr.AddReference("Microsoft.VisualBasic")
        from Microsoft.VisualBasic import Interaction
        answer = Interaction.InputBox("நிமிடம் அல்லது நேரம், பிறகு செய்தி.\nஉதாரணம்:  10 tea குடி\n14:45 position பாரு",
                                      "Reminder", "", -1, -1).strip()
        if not answer:
            return
        when, _, what = answer.partition(" ")
        try:
            if ":" in when:
                now = time.localtime()
                hh, mm = (int(x) for x in when.split(":"))
                if not (0 <= hh < 24 and 0 <= mm < 60):
                    raise ValueError
                at = time.mktime((now.tm_year, now.tm_mon, now.tm_mday, hh, mm, 0, 0, 0, -1))
                if at <= time.time():
                    at += 86400                        # நேரம் கடந்திருந்தால் நாளை
            else:
                at = time.time() + max(1, int(when)) * 60
        except (ValueError, OverflowError):
            st.update(quip="⏰ புரியல. 10 tea குடி மாதிரி எழுது", quip_until=time.time() + 4.0)
            return
        core.setting("reminders", core.cfg.get("reminders", []) + [[at, what or "நீ வச்ச reminder!"]])
        st.update(quip="⏰ Reminder வச்சாச்சு", quip_until=time.time() + 3.0)

    remind.DropDownItems.Add("✏️ Custom...").Click += custom_reminder
    menu.Items.Add("🌐 தமிழ் / English").Click += lambda *_: core.setting(
        "lang", "ta" if core.cfg.get("lang") == "en" else "en")
    menu.Items.Add("ஆப் திற / Open").Click += lambda *_: threading.Thread(target=on_open, daemon=True).start()

    def do_bless(*_):
        now = time.time()
        quips = QUIPS_EN if core.cfg.get("lang") == "en" else QUIPS_TA
        st.update(act="bless", act_until=now + 2.0, quip=with_name(quips[st["quip_idx"] % len(quips)]),
                  quip_until=now + 2.3, quip_idx=st["quip_idx"] + 1)
        add_sparks(7)

    menu.Items.Add("✨ ஆசி / Bless").Click += do_bless
    menu.Items.Add("மறை / Hide").Click += lambda *_: form.Hide()
    menu.Items.Add("❌ முழுவதும் மூடு / Exit").Click += lambda *_: getattr(core, "quit", lambda: None)()
    form.ContextMenuStrip = menu

    def down(_, e):
        if e.Button == MouseButtons.Left:
            st["drag"] = (e.X, e.Y)
            do_bless()
            threading.Thread(target=on_touch, daemon=True).start()

    def move(_, e):
        if st["drag"]:
            p = Cursor.Position
            form.Location = Point(p.X - st["drag"][0], p.Y - st["drag"][1])

    def closing(_, e):
        if e.CloseReason == CloseReason.UserClosing:
            e.Cancel = True

    form.MouseDown += down
    form.MouseMove += move
    def drop(*_):
        if st["drag"]:
            st.update(drag=None)
            core.setting("pet_pos", [form.Location.X, form.Location.Y])

    form.MouseUp += drop
    form.DoubleClick += lambda *_: threading.Thread(target=on_open, daemon=True).start()
    form.FormClosing += closing

    timer = Timer()
    timer.Interval = 80
    timer.Tick += render
    timer.Start()
    _ = form.Handle

    def visible(on):
        def apply():
            if on and not form.Visible:
                st["land"] = time.time()
            form.Show() if on else form.Hide()
            if on:
                render()
        if form.InvokeRequired:
            form.BeginInvoke(Action(apply))
        else:
            apply()

    visible.keep = (form, timer, B, P, font, qfont, fmt, menu)
    render()
    return visible
