"""Desktop pet: native Windows transparent window (WebView இல்லை).
Photoreal 3D-shaded Sacred Golden Vel (வேல்) with bevelled metallic blade, rotating halo,
iridescent peacock feather, fluttering crimson ribbon, sparkles, mini voice wave & zero GDI leaks."""
import math, random, threading, time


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


def create(core, on_open, on_touch):
    """GUI thread-ல் அழைக்க வேண்டும். visible(True/False) function திருப்பித் தரும்."""
    import clr
    clr.AddReference("System.Drawing")
    clr.AddReference("System.Windows.Forms")
    from System import Action
    from System.Drawing import (Bitmap, Color, Font, FontStyle, Graphics, GraphicsUnit, Pen, Point,
                                RectangleF, Size, SolidBrush, StringAlignment, StringFormat, StringTrimming)
    from System.Drawing.Drawing2D import GraphicsPath, LinearGradientBrush, SmoothingMode
    from System.Windows.Forms import (CloseReason, ContextMenuStrip, Cursor, Form, FormBorderStyle,
                                      FormStartPosition, MouseButtons, PictureBox, Screen, Timer)

    rgb = lambda h, a=255: Color.FromArgb(a, int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    key = rgb("010203")
    form, box = Form(), PictureBox()
    probe = form.CreateGraphics()
    k = probe.DpiX / 96.0
    probe.Dispose()
    lw, lh = 220.0, 272.0
    w, h = int(lw * k), int(lh * k)
    form.Text = "Vel Nanban Pet"
    form.FormBorderStyle = getattr(FormBorderStyle, "None")
    form.ShowInTaskbar, form.TopMost = False, True
    form.StartPosition = FormStartPosition.Manual
    form.BackColor = form.TransparencyKey = box.BackColor = key
    form.ClientSize = box.Size = Size(w, h)
    area = Screen.PrimaryScreen.WorkingArea
    form.Location = Point(area.Right - w - int(14 * k), area.Bottom - h - int(10 * k))
    form.Controls.Add(box)

    font = Font("Nirmala UI", 11.5, FontStyle.Regular, GraphicsUnit.Pixel)
    qfont = Font("Nirmala UI", 10.5, FontStyle.Bold, GraphicsUnit.Pixel)
    fmt = StringFormat()
    fmt.Alignment = fmt.LineAlignment = StringAlignment.Center
    fmt.Trimming = StringTrimming.EllipsisWord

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
              quip="", quip_until=0.0, quip_idx=0, sparks=[])

    def add_sparks(n=5):
        now = time.time()
        for _ in range(n):
            st["sparks"].append([
                random.uniform(74.0, 148.0),
                random.uniform(118.0, 214.0),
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
        g.Clear(key)
        g.SmoothingMode = SmoothingMode.AntiAlias
        g.ScaleTransform(float(k), float(k))

        if show_bub and st["text"]:
            rounded_rect(g, 8.0, 6.0, 204.0, 88.0, 14.0, B["bub"], P["bub"])
            g.DrawString(st["text"], font, B["txt"], RectangleF(16.0, 11.0, 188.0, 78.0), fmt)
        elif show_quip and st["quip"]:
            rounded_rect(g, 38.0, 68.0, 144.0, 25.0, 12.0, B["pill"], P["bub"])
            g.DrawString(st["quip"], qfont, B["gold_txt"], RectangleF(42.0, 70.0, 136.0, 21.0), fmt)

        dx = dy = rot = halo_extra = 0.0
        sx_scale = 1.0
        if talk:
            dy = -3.0 + 3.0 * math.sin(now * 8.0)
            halo_extra = 8.0 + 4.0 * abs(math.sin(now * 7.5))
        elif act == "bless":
            dy = -9.0 * abs(math.sin(now * 3.2))
            halo_extra = 12.0 * abs(math.sin(now * 3.2))
        elif act == "velPulse":
            halo_extra = 11.0 * abs(math.sin(now * 6.0))
        elif act == "sway":
            rot = 6.0 * math.sin(now * 2.8)
            dy = -3.0
        elif act == "spin":
            p = (now % 1.2) / 1.2
            sx_scale = max(0.18, abs(math.cos(p * math.pi)))
            dy = -5.0 * math.sin(p * math.pi)
        elif act == "shake":
            dx = 5.0 * math.sin(now * 36.0)
        else:
            dy = 4.0 * math.sin(now * 2.1)

        cx, cy = 110.0 + dx, 160.0 + dy

        # Rotating sun-ray divine halo
        hb = B["halo_alert"] if st["mood"] == "alert" else B["halo"]
        hr = 48.0 + halo_extra
        oval(g, hb, cx, cy - 8.0, hr, hr)
        oval(g, B["halo2"], cx, cy - 8.0, 32.0 + halo_extra * 0.4, 32.0 + halo_extra * 0.4)
        for i in range(8):
            ang = now * 0.6 + i * (math.pi / 4.0)
            r1, r2 = 34.0, 50.0 + halo_extra * 0.5
            g.DrawLine(P["ray"], cx + math.cos(ang) * r1, (cy - 8.0) + math.sin(ang) * r1,
                       cx + math.cos(ang) * r2, (cy - 8.0) + math.sin(ang) * r2)

        # Transform around Vel center for sway / 3D spin
        g.TranslateTransform(float(cx), float(cy + 40.0))
        g.RotateTransform(float(rot))
        g.ScaleTransform(float(sx_scale), 1.0)
        g.TranslateTransform(-80.0, -162.0)

        # Swaying Peacock Feather
        g.TranslateTransform(84.0, 126.0)
        g.RotateTransform(float(5.5 * math.sin(now * 2.5)))
        g.TranslateTransform(-84.0, -126.0)
        feather = GraphicsPath()
        feather.AddBezier(88.0, 124.0, 114.0, 96.0, 128.0, 62.0, 136.0, 56.0)
        feather.AddBezier(136.0, 56.0, 138.0, 78.0, 124.0, 110.0, 92.0, 126.0)
        g.FillPath(B["feather"], feather)
        feather.Dispose()
        oval(g, B["fblue"], 124.0, 72.0, 8.0, 10.0)
        oval(g, B["fnavy"], 124.0, 72.0, 3.8, 4.8)
        oval(g, B["white"], 122.0, 69.0, 1.5, 1.5)

        # Reset for main Vel body
        g.ResetTransform()
        g.ScaleTransform(float(k), float(k))
        g.TranslateTransform(float(cx), float(cy + 40.0))
        g.RotateTransform(float(rot))
        g.ScaleTransform(float(sx_scale), 1.0)
        g.TranslateTransform(-80.0, -162.0)

        # Crimson Silk Ribbon
        rb_sway = 5.0 * math.sin(now * 3.0)
        rib = GraphicsPath()
        rib.AddPolygon([Point(72, 132), Point(int(56 + rb_sway), 160), Point(76, 138)])
        rib.AddPolygon([Point(88, 132), Point(int(102 - rb_sway), 162), Point(84, 138)])
        g.FillPath(B["crimson"], rib)
        rib.Dispose()

        # Turned 3D Brass Shaft
        sgrad = LinearGradientBrush(RectangleF(74.0, 130.0, 12.0, 64.0), rgb("784605"), rgb("fff2b0"), 0.0)
        g.FillRectangle(sgrad, 75.2, 130.0, 9.6, 62.0)
        sgrad.Dispose()
        g.FillRectangle(B["gold"], 73.0, 148.0, 14.0, 3.2)
        g.FillRectangle(B["gold"], 73.0, 174.0, 14.0, 3.2)

        # Ornate Collar + Ruby/Emerald Gems
        g.FillRectangle(B["gold"], 64.0, 125.0, 32.0, 9.0)
        g.FillRectangle(B["crimson"], 64.0, 125.0, 32.0, 3.8)
        oval(g, B["crimson"], 80.0, 131.5, 2.8, 2.8)
        oval(g, B["emerald"], 71.0, 131.0, 1.8, 1.8)
        oval(g, B["emerald"], 89.0, 131.0, 1.8, 1.8)

        # Bevelled 3D Golden Vel Blade (Left bright gold + Right dark burnished gold)
        bl = GraphicsPath()
        bl.AddBezier(80.0, 18.0, 66.0, 42.0, 42.0, 68.0, 46.0, 97.0)
        bl.AddBezier(46.0, 97.0, 49.0, 118.0, 64.0, 127.0, 80.0, 127.0)
        bl.AddLine(80.0, 127.0, 80.0, 18.0)
        gl = LinearGradientBrush(RectangleF(44.0, 18.0, 38.0, 110.0), rgb("fff8d4"), rgb("c48010"), 55.0)
        g.FillPath(gl, bl)
        gl.Dispose()
        bl.Dispose()

        br = GraphicsPath()
        br.AddBezier(80.0, 18.0, 94.0, 42.0, 118.0, 68.0, 114.0, 97.0)
        br.AddBezier(114.0, 97.0, 111.0, 118.0, 96.0, 127.0, 80.0, 127.0)
        br.AddLine(80.0, 127.0, 80.0, 18.0)
        gr = LinearGradientBrush(RectangleF(78.0, 18.0, 38.0, 110.0), rgb("d49118"), rgb("ffe794"), 125.0)
        g.FillPath(gr, br)
        gr.Dispose()
        br.Dispose()

        g.DrawLine(P["spine"], 80.0, 20.0, 80.0, 124.0)
        for vy in (68.0, 73.0, 78.0):
            g.DrawLine(P["white"], 64.0, vy, 96.0, vy)
        oval(g, B["crimson"], 80.0, 73.0, 4.0, 4.0)
        oval(g, B["gold_hi"], 80.0, 78.8, 1.5, 1.5)

        # Diamond Tip Sparkle
        sr = 3.2 + 1.8 * abs(math.sin(now * 5.0))
        oval(g, B["spark"], 80.0, 15.0, sr, sr)

        # Mini animated voice waveform bar under Vel when speaking or listening
        g.ResetTransform()
        g.ScaleTransform(float(k), float(k))
        if talk or listening:
            rounded_rect(g, 82.0, 248.0, 56.0, 18.0, 9.0, B["badge_bg"], P["bub"])
            wb = B["wave_listen"] if (listening and not talk) else B["wave"]
            for i in range(5):
                bh = 4.0 + 9.0 * abs(math.sin(now * 10.5 + i * 1.15))
                bx = 93.0 + i * 8.0
                g.FillRectangle(wb, bx, 257.0 - bh / 2.0, 3.6, bh)

        # Rising golden sparkles
        alive = []
        for sx, sy, vx, vy, t0, life in st["sparks"]:
            el = now - t0
            if el < life:
                r = 3.0 * (1.0 - el / life)
                if r > 0.4:
                    oval(g, B["spark"], sx + vx * el, sy + vy * el, r, r)
                alive.append([sx, sy, vx, vy, t0, life])
        st["sparks"] = alive

        g.Dispose()
        old, box.Image = box.Image, bmp
        if old is not None:
            old.Dispose()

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
    box.ContextMenuStrip = menu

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

    box.MouseDown += down
    box.MouseMove += move
    box.MouseUp += lambda *_: st.update(drag=None)
    box.DoubleClick += lambda *_: threading.Thread(target=on_open, daemon=True).start()
    form.FormClosing += closing

    timer = Timer()
    timer.Interval = 80
    timer.Tick += render
    timer.Start()
    _ = form.Handle

    def visible(on):
        def apply():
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
