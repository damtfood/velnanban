"""Desktop pet: Windows transparent window. மயிலுடன் முருகன் (ui/assets/pet), குரல் bubble, wave."""
import ctypes, glob, math, os, random, threading, time


QUIPS_TA = (
    "வெற்றி வேல்! ✨",
    "முருகன் துணை!",
    "பொறுமையா இருடா!",
    "SL மறக்காதே!",
    "நல்ல chance வரும்!",
    "தண்ணி குடிச்சியா?",
)
QUIPS_EN = (
    "Vetri Vel! ✨",
    "Murugan is with you!",
    "Stay patient, macha!",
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
    from System.Drawing import (Bitmap, Color, Font, FontStyle, Graphics, GraphicsUnit, Pen, Point,
                                RectangleF, Size, SolidBrush, StringAlignment, StringFormat, StringTrimming)
    from System.Drawing.Drawing2D import GraphicsPath, InterpolationMode, SmoothingMode
    from System.Drawing.Text import TextRenderingHint
    from System.Windows.Forms import (CloseReason, ContextMenuStrip, Cursor, Form, FormBorderStyle,
                                      FormStartPosition, MouseButtons, Screen, Timer)

    rgb = lambda h, a=255: Color.FromArgb(a, int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    key = rgb("010203")
    form = Form()
    probe = form.CreateGraphics()
    k = probe.DpiX / 96.0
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

    def render(*_):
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
            rounded_rect(g, 78.0, 68.0, 144.0, 25.0, 12.0, B["pill"], P["bub"])
            g.DrawString(st["quip"], qfont, B["gold_txt"], RectangleF(82.0, 70.0, 136.0, 21.0), fmt)

        # மனநிலைக்கு ஏற்ற pose: alert/happy = பறக்கும், சில நேரம் சவாரி, இல்லையேல் அருகில் நிற்கும்
        # message வரும்போது: நின்று பேசுவார். இல்லையேல் சும்மா நிற்பார். பறப்பது app திறக்கும்போது மட்டும்.
        speaking = talk or (show_bub and age < 1.5 + n * 0.07)
        if show_bub or talk:
            st["land"] = 0.0
        t = now - st["land"]
        dx = dy = 0.0
        if t < 2.2:                     # பறந்து மெதுவா இறங்குதல்
            left = (1.0 - t / 2.2) ** 3
            name, dy, dx = "flying_up", -95.0 * left, 45.0 * left
        elif clips["dismount"] and t < 2.2 + len(clips["dismount"]) / 12.0:
            name = "dismount"           # மயிலில் இருந்து இறங்குதல் (video)
        else:
            name = "standing_beside"
            dx = 4.0 * math.sin(now * 36.0) if act == "shake" and not speaking else 0.0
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

        g.Dispose()
        paint_layered(form.Handle.ToInt64(), bmp.GetHbitmap(Color.FromArgb(0)).ToInt64(), w, h)
        bmp.Dispose()

    menu = ContextMenuStrip()
    menu.Items.Add("ஆப் திற / Open").Click += lambda *_: threading.Thread(target=on_open, daemon=True).start()

    def do_bless(*_):
        now = time.time()
        quips = QUIPS_EN if core.cfg.get("lang") == "en" else QUIPS_TA
        st.update(act="bless", act_until=now + 2.0, quip=quips[st["quip_idx"] % len(quips)],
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
    form.MouseUp += lambda *_: st.update(drag=None)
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
