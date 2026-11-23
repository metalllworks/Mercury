#!/usr/bin/env python3
"""Settings. Every control changes real configuration: xrandr, wpctl, NetworkManager, BlueZ, systemd, polkit-authorised files. No placeholders."""
import argparse, glob, json, os, pwd, re, shlex, shutil, subprocess, sys, threading, time
from trident.apps.base import *
from mercury import deviceinfo as DI, hermes
from trident import aquatica as AQ
CONF = os.path.expanduser("~/.config/mercury/shell.json")
def page_box(title, sub=None):
    b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=24); b.pack_start(text(title, 24, bold=True), False, False, 0)
    if sub: l = Gtk.Label(label=sub, xalign=0, wrap=True); b.pack_start(l, False, False, 0)
    return b
def section(title, sub=None):
    v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); v.set_margin_top(14); v.pack_start(text(title, 17, bold=True), False, False, 0)
    if sub: l = Gtk.Label(label=sub, xalign=0, wrap=True); l.get_style_context().add_class("dim-label"); v.pack_start(l, False, False, 0)
    return v
def row(box, label, widget):
    h = Gtk.Box(spacing=12); l = Gtk.Label(label=label, xalign=0, wrap=True); l.set_valign(Gtk.Align.CENTER); widget.set_valign(Gtk.Align.CENTER)
    h.set_size_request(-1, 40); h.pack_start(l, True, True, 0); h.pack_end(widget, False, False, 0); box.pack_start(h, False, False, 0); return h
def btn(label, fn):
    b = Gtk.Button(label=label); b.connect("clicked", lambda *_: fn()); return b
def conf_get():
    try: return json.load(open(CONF))
    except (OSError, ValueError): return {}
def conf_set(**k):
    d = conf_get(); d.update(k); os.makedirs(os.path.dirname(CONF), exist_ok=True); json.dump(d, open(CONF, "w"))
CHIPS = {"personalization": ("preferences-desktop-wallpaper", "#bf5af2"), "display": ("video-display", "#0a84ff"), "sound": ("audio-volume-high", "#ff375f"), "network": ("network-wireless", "#0a84ff"),
         "bluetooth": ("bluetooth-active", "#0a84ff"), "devices": ("input-keyboard", "#8e8e93"), "storage": ("drive-harddisk", "#8e8e93"), "applications": ("view-app-grid", "#5e5ce6"),
         "accounts": ("system-users", "#0a84ff"), "timemachine": ("document-open-recent", "#30d158"), "security": ("security-high", "#30d158"), "privacy": ("changes-prevent", "#0a84ff"), "accessibility": ("preferences-desktop-accessibility", "#0a84ff"),
         "power": ("battery-full", "#30d158"), "updates": ("software-update-available", "#ff9f0a"), "datetime": ("preferences-system-time", "#ff9f0a"), "system": ("dialog-information", "#8e8e93"), "activation": ("dialog-password", "#ffd60a"),
         "recovery": ("view-refresh", "#ff453a"), "developer": ("utilities-terminal", "#636366"), "assistant": ("trident-assistant", "#bf5af2")}
class S:
    def __init__(self, start, solo):
        self.w = window("Settings", 1080, 720); self.st = Gtk.Stack(); self.st.set_transition_type(Gtk.StackTransitionType.CROSSFADE); self.pages = {}
        names = [("personalization", "Personalization", self.personalization), ("display", "Display", self.display), ("sound", "Sound", self.sound), ("network", "Network", self.network), ("bluetooth", "Bluetooth", self.bluetooth), ("devices", "Devices", self.devices), ("storage", "Storage", self.storage), ("applications", "Applications", self.applications), ("accounts", "Accounts", self.accounts), ("security", "Security", self.security), ("privacy", "Privacy", self.privacy), ("accessibility", "Accessibility", self.accessibility), ("power", "Power", self.power), ("updates", "Updates", self.updates), ("assistant", "Mercury Assistant", self.assistant), ("datetime", "Date & Time", self.datetime), ("system", "System information", self.system), ("activation", "Activation", self.activation), ("timemachine", "Time Machine", self.timemachine), ("recovery", "Recovery", self.recovery), ("developer", "Developer settings", self.developer)]
        self.builders = {k: f for k, _, f in names}; p = Gtk.Paned(); self.w.add(p); side = Gtk.ListBox(); side.set_selection_mode(Gtk.SelectionMode.BROWSE); self.keys = []
        for k, n, _ in names:
            r = Gtk.ListBoxRow(); h = Gtk.Box(spacing=12); [f(8) for f in (h.set_margin_start, h.set_margin_end)]; [f(5) for f in (h.set_margin_top, h.set_margin_bottom)]; ic, col = CHIPS.get(k, ("preferences-system", "#8e8e93")); h.pack_start(AQ.chip(ic, col), False, False, 0)
            l = Gtk.Label(label=n, xalign=0); l.get_style_context().add_class("sidebar-row"); h.pack_start(l, True, True, 0); r.add(h); side.add(r); self.keys.append(k)
        [f(10) for f in (side.set_margin_start, side.set_margin_end, side.set_margin_top, side.set_margin_bottom)]
        side.connect("row-selected", lambda _, r: r and self.show(self.keys[r.get_index()]))
        if not solo: p.pack1(scrolled(side), False, False); p.set_position(250)
        p.pack2(self.st, True, False); self.w.show_all(); start = start if start in self.builders else "personalization"; self.show(start); side.select_row(side.get_row_at_index(self.keys.index(start)))
        if solo: self.w.set_title(dict((k, n) for k, n, _ in names)[start])
    def show(self, k):
        if k not in self.pages:
            c = scrolled(self.builders[k]()); c.show_all(); self.st.add_named(c, k); self.pages[k] = c
        self.st.set_visible_child_name(k)
    def reload(self, k):
        if k in self.pages: self.st.remove(self.pages.pop(k))
        self.show(k)
    def personalization(self):
        b = page_box("Personalization"); self.aquatica(b); self._corners(b); pic = Gtk.FileChooserButton(title="Choose a wallpaper"); f = Gtk.FileFilter(); f.add_pixbuf_formats(); f.set_name("Images"); pic.add_filter(f); w = conf_get().get("wallpaper"); w and pic.set_filename(w); pic.connect("file-set", lambda c: conf_set(wallpaper=c.get_filename())); row(b, "Wallpaper", pic); row(b, "Original wallpaper", btn("Restore", lambda: conf_set(wallpaper=asset("wallpaper.png"))))
        fs = Gtk.ComboBoxText(); [fs.append_text(x) for x in ("Trident", "Adwaita-dark", "HighContrastInverse")]; fs.set_active(0); fs.connect("changed", lambda c: self._gtk("gtk-theme-name", c.get_active_text())); row(b, "App style (new windows)", fs); return b
    def aquatica(self, b):
        """Aquatica: one slider for how much glass every surface shows, plus icon and accent colours. Applies live."""
        from trident import aquatica as AQ
        st = AQ.settings(); h = Gtk.Label(xalign=0); h.set_markup("<b>Aquatica</b>  <span foreground='#a9adb7'>liquid glass with a dark tint</span>"); h.set_margin_top(4); b.pack_start(h, False, False, 0)
        g = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1); g.set_value(st["glass"]); g.set_size_request(320, -1); g.set_draw_value(True); g.set_value_pos(Gtk.PositionType.RIGHT)
        pend = [None]
        def moved(sc):
            if pend[0]: GLib.source_remove(pend[0])
            pend[0] = GLib.timeout_add(150, lambda: (AQ.save(glass=int(sc.get_value())), pend.__setitem__(0, None), False)[-1])
        g.connect("value-changed", moved); row(b, "Glass (0 solid, 100 clearest)", g)
        colours = [("White (the logo)", "#ffffff"), ("Silver", "#c9ccd3"), ("Ice blue", "#a8d4ff"), ("Original app colours", "original")]
        ic = Gtk.ComboBoxText(); [ic.append_text(n) for n, _ in colours]; ic.set_active(next((i for i, (_, v) in enumerate(colours) if v == st["icon_color"]), 0)); ic.connect("changed", lambda c: AQ.save(icon_color=colours[c.get_active()][1])); row(b, "Taskbar and menu icon colour", ic)
        ac = Gtk.ColorButton(); rgba = Gdk.RGBA(); rgba.parse(st["accent"]); ac.set_rgba(rgba)
        ac.connect("color-set", lambda c: AQ.save(accent="#%02x%02x%02x" % tuple(int(x * 255) for x in (c.get_rgba().red, c.get_rgba().green, c.get_rgba().blue)))); row(b, "Accent colour", ac)
        # Taskbar and desktop
        h2 = Gtk.Label(xalign=0); h2.set_markup("<b>Taskbar and desktop</b>"); h2.set_margin_top(10); b.pack_start(h2, False, False, 0)
        c = conf_get(); sz = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 60, 150, 5); sz.set_value(float(c.get("ui_size", 1.0)) * 100); sz.set_size_request(320, -1); sz.add_mark(100, Gtk.PositionType.BOTTOM, "Auto")
        pend = [None]
        def size_moved(sc):
            if pend[0]: GLib.source_remove(pend[0])
            pend[0] = GLib.timeout_add(400, lambda: (conf_set(ui_size=round(sc.get_value() / 100, 2)), subprocess.Popen(["pkill", "-u", str(os.getuid()), "-f", "python3 -m trident.shell"]), pend.__setitem__(0, None), False)[-1])
        sz.connect("value-changed", size_moved); row(b, "Taskbar, menu and icon size (100 = right for this screen)", sz)
        for label, key, default in (("Always hide the strips (they slide in at the top edge)", "autohide_always", False), ("Recommended apps and files in the start menu", "start_recommended", True), ("Story of the day in the start menu", "start_story", True), ("Show files on the desktop", "desktop_icons", True), ("24-hour clock", "clock_24h", False), ("Show seconds on the clock", "clock_seconds", False)):
            sw = Gtk.Switch(); sw.set_active(c.get(key, default)); sw.connect("notify::active", lambda w_, _p, k=key: conf_set(**{k: w_.get_active()})); row(b, label, sw)
        # Performance
        from trident import perf as PF
        h4 = Gtk.Label(xalign=0); h4.set_markup("<b>Performance</b>"); h4.set_margin_top(10); b.pack_start(h4, False, False, 0)
        modes = [("auto", f"Automatic (now: {PF.current().capitalize()})"), ("full", "Full: blur and every effect"), ("balanced", "Balanced: smooth, no blur"), ("lightweight", "Lightweight: for old or slow PCs")]
        pm = Gtk.ComboBoxText(); [pm.append_text(n) for _, n in modes]; pm.set_active([k for k, _ in modes].index(PF.chosen()))
        def pm_changed(cb):
            conf_set(performance=modes[cb.get_active()][0]); AQ.dialog(self.w, "Applies the next time you sign in", "Sign out and back in to switch.", buttons=(("OK", True),))
        pm.connect("changed", pm_changed); row(b, "Visual effects", pm)
        # Window effects (KWin)
        h3 = Gtk.Label(xalign=0); h3.set_markup("<b>Window effects</b>"); h3.set_margin_top(10); b.pack_start(h3, False, False, 0)
        def kwin_get(k, d):
            v = out(f"kreadconfig6 --file kwinrc --group Plugins --key {k}Enabled 2>/dev/null"); return d if not v else v == "true"
        def kwin_set(k, on):
            fx = conf_get().get("effects", {}); fx[k] = on; conf_set(effects=fx)   # remembered for Full mode, which re-applies them at sign-in
            sh(["kwriteconfig6", "--file", "kwinrc", "--group", "Plugins", "--key", f"{k}Enabled", "true" if on else "false"]); sh("dbus-send --session --type=signal /KWin org.kde.KWin.reloadConfig")
        for label, k, d in (("Wobbly windows when you drag them", "wobblywindows", True), ("Magic Lamp when windows open, close, minimise or change desk", "mercurylamp", True), ("Blur behind glass", "blur", True)):
            sw = Gtk.Switch(); sw.set_active(kwin_get(k, d)); sw.connect("notify::active", lambda w_, _p, k=k: kwin_set(k, w_.get_active())); row(b, label, sw)
        sep = Gtk.Separator(); sep.set_margin_top(6); sep.set_margin_bottom(6); b.pack_start(sep, False, False, 0)
    def _gtk(self, k, v):
        p = os.path.expanduser("~/.config/gtk-3.0/settings.ini"); os.makedirs(os.path.dirname(p), exist_ok=True); s = open(p).read() if os.path.exists(p) else "[Settings]\n"; s = re.sub(rf"^{re.escape(k)}=.*\n", "", s, flags=re.M) + f"{k}={v}\n"; open(p, "w").write(s); setattr(Gtk.Settings.get_default().props, k.replace("-", "_"), v)
    def _night(self, b):
        """Night Shift: warmer colours in the evening. On by hand, or on a schedule."""
        from trident import macos as MAC
        ns = {**MAC.NIGHT_DEFAULT, **conf_get().get("night_shift", {})}; save = lambda **k: conf_set(night_shift={**MAC.NIGHT_DEFAULT, **conf_get().get("night_shift", {}), **k})
        b.pack_start(text("Night Shift", 20, bold=True), False, False, 4)
        sw = Gtk.Switch(); sw.set_active(ns["scheduled"]); sw.connect("state-set", lambda _s, v: (save(scheduled=v, paused=""), False)[1]); row(b, "Turn on automatically on a schedule", sw)
        h = Gtk.Box(spacing=8)
        for k in ("from", "to"):
            e = Gtk.Entry(); e.set_width_chars(6); e.set_text(ns[k]); h.pack_start(Gtk.Label(label=k.capitalize()), False, False, 0); h.pack_start(e, False, False, 0)
            def done(e_, *_a, k=k):
                v = e_.get_text().strip(); ok = re.fullmatch(r"([01]?\d|2[0-3]):[0-5]\d", v)
                e_.get_style_context().remove_class("error") if ok else e_.get_style_context().add_class("error")
                if ok: save(**{k: v.zfill(5)})
                return False
            e.connect("activate", done); e.connect("focus-out-event", done)
        row(b, "Schedule (24-hour clock)", h)
        now = Gtk.Switch(); now.set_active(ns["on"]); now.connect("state-set", lambda _s, v: (save(on=v, paused="" if v else MAC.pause_until(ns)), False)[1]); row(b, "On now, until I turn it off", now)
        w = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 10, 100, 5); w.set_size_request(260, -1); w.set_value(ns["warmth"]); w.set_draw_value(False)
        w.connect("value-changed", lambda s_: GLib.timeout_add(250, lambda v=s_.get_value(): (save(warmth=int(v)) if abs(v - s_.get_value()) < .1 else None, False)[1])); row(b, "Colour temperature (less warm … more warm)", w)
    def _corners(self, b):
        """Hot corners: rest the pointer in a screen corner to run an action, like macOS."""
        from trident import macos as MAC
        cur = {**MAC.DEFAULT_CORNERS, **conf_get().get("hot_corners", {})}; b.pack_start(text("Hot corners", 20, bold=True), False, False, 4)
        g = Gtk.Grid(column_spacing=12, row_spacing=8)
        for i, (k, lbl) in enumerate((("tl", "Top left"), ("tr", "Top right"), ("bl", "Bottom left"), ("br", "Bottom right"))):
            c = Gtk.ComboBoxText()
            for a, n in MAC.CORNER_ACTIONS.items(): c.append(a, n)
            c.set_active_id(cur.get(k, "none")); c.connect("changed", lambda c_, k=k: conf_set(hot_corners={**MAC.DEFAULT_CORNERS, **conf_get().get("hot_corners", {}), k: c_.get_active_id()}))
            g.attach(Gtk.Label(label=lbl, xalign=0), (i % 2) * 2, i // 2, 1, 1); g.attach(c, (i % 2) * 2 + 1, i // 2, 1, 1)
        b.pack_start(g, False, False, 0)
    def display(self):
        """One card per monitor, plus the arrangement. Every change goes through trident.displays in one xrandr call."""
        from trident import displays as D
        b = page_box("Display", "Changes apply right away and are remembered for your next login.")
        self._night(b)
        arr = D.arranger(self.w); b.pack_start(arr, False, False, 0); mons = arr.state["mons"]
        def commit(note=None):
            errs = D.apply(mons)
            if errs: error(self.w, "That setting didn't work", errs[0])
            else: D.save(mons); arr.redraw()
        if len(mons) > 1:
            mainc = Gtk.ComboBoxText(); [mainc.append_text(f"Display {i + 1}  ({m['name']})") for i, m in enumerate(mons)]
            mainc.set_active(next((i for i, m in enumerate(mons) if m["primary"]), 0))
            def on_mainc(c):
                if c.get_active() < 0 or mons[c.get_active()]["primary"]: return
                for i, o in enumerate(mons): o["primary"] = i == c.get_active()
                commit(); subprocess.Popen(["pkill", "-u", str(os.getuid()), "-f", "python3 -m trident.shell"])   # the desktop moves to the new main display
            mainc.connect("changed", on_mainc); row(b, "Main display (taskbar, start menu and desktop icons)", mainc)
            lu = Gtk.ComboBoxText(); [lu.append_text(t) for t in ("Keep my arrangement", "Side by side, tops in line", "Side by side, centres in line", "Side by side, bottoms in line")]; lu.set_active(0)
            def on_lu(c):
                if c.get_active() > 0: D.line_up(mons, ("tops", "centres", "bottoms")[c.get_active() - 1]); commit()
            lu.connect("changed", on_lu); row(b, "Line up", lu)
        for i, m in enumerate(mons):
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8); card.get_style_context().add_class("cc-row"); card.set_margin_top(8)
            h = Gtk.Label(xalign=0); h.set_markup(f"<b>Display {i + 1}</b>  <span foreground='#a9adb7'>{GLib.markup_escape_text(m['name'])}</span>"); card.pack_start(h, False, False, 0)
            modes = sorted(m["modes"], key=lambda k: -int(k.split("x")[0]) * int(k.split("x")[1]))
            asp = Gtk.ComboBoxText(); aspects = ["All"] + sorted({D.aspect(*map(int, k.split("x"))) for k in modes}); [asp.append_text(x) for x in aspects]; asp.set_active(0)
            res = Gtk.ComboBoxText(); rate = Gtk.ComboBoxText(); rot = Gtk.ComboBoxText(); [rot.append_text(D.ROT_NAME[r]) for r in D.ROT]; rot.set_active(D.ROT.index(m["rotation"]))
            main = Gtk.Switch(); main.set_active(m["primary"])
            def fill_res(_=None, m=m, modes=modes, res=res, asp=asp):
                want = asp.get_active_text(); res.remove_all(); res.keys = []
                for k in modes:
                    w_, h_ = map(int, k.split("x"))
                    if want in (None, "All") or D.aspect(w_, h_) == want: res.append_text(D.friendly(w_, h_)); res.keys.append(k)
                if m["mode"] in res.keys: res.set_active(res.keys.index(m["mode"]))
            def fill_rate(_=None, m=m, rate=rate):
                rate.remove_all(); k = m["mode"] or m["preferred"]; listed = sorted(m["modes"].get(k, []), reverse=True); top = max(listed) if listed else 60
                rate.vals = [round(top + o) for o in range(D.OVERCLOCK, 0, -5)] + listed
                for v in rate.vals: rate.append_text(f"{v:.0f} Hz" + ("  (overclock)" if v > top + .5 else ""))
                if m["rate"] in rate.vals: rate.set_active(rate.vals.index(m["rate"]))
            fill_res(); fill_rate()
            def on_res(c, m=m, rate=rate, fill_rate=fill_rate):
                if c.get_active() < 0: return
                k = c.keys[c.get_active()]; D.resize(mons, mons.index(m), lambda o: o.update(mode=k, rate=None)); fill_rate(); commit()
            def on_rate(c, m=m):
                if c.get_active() < 0: return
                v = c.vals[c.get_active()]; k = m["mode"] or m["preferred"]
                try:
                    if v not in m["modes"].get(k, []):
                        if not confirm(self.w, f"Run this display at {v:.0f} Hz?", "That's above what the monitor reports. Most monitors handle a small overclock; if the screen goes black, wait 15 seconds and it switches back.", "Try it"): return
                        old = dict(m); m["mode"] = D._custom_mode(m, *map(int, k.split("x")), v); m["rate"] = None; commit()
                        if not confirm(self.w, "Keep this refresh rate?", "Choose Keep if the picture looks right.", "Keep"): m.update(old); commit()
                    else: m["rate"] = v; commit()
                except RuntimeError as e: error(self.w, "That refresh rate didn't work", str(e))
            def on_rot(c, m=m): D.rotate(mons, mons.index(m), D.ROT[c.get_active()]); commit()
            def on_main(sw, _p, m=m):
                if sw.get_active():
                    for o in mons: o["primary"] = o is m
                    commit()
            asp.connect("changed", fill_res); res.connect("changed", on_res); rate.connect("changed", on_rate); rot.connect("changed", on_rot); main.connect("notify::active", on_main)
            row(card, "Aspect ratio", asp); row(card, "Resolution", res); row(card, "Refresh rate", rate); row(card, "Orientation", rot); row(card, "Main display", main)
            # Display area: shrink and move the picture inside the panel, e.g. to work around a cracked corner.
            ar = m.get("area") or [1, 0, 0]; mw, mh = D.size(m)
            sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 50, 100, 1); sc.set_value(ar[0] * 100); sc.set_size_request(240, -1)
            sx = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1); sx.set_size_request(240, -1); sy = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1); sy.set_size_request(240, -1)
            sx.set_value(ar[1] / max(1, mw * (1 - ar[0])) * 100 if ar[0] < 1 else 50); sy.set_value(ar[2] / max(1, mh * (1 - ar[0])) * 100 if ar[0] < 1 else 50)
            pend = [None]
            def on_area(*_, m=m, sc=sc, sx=sx, sy=sy, mw=mw, mh=mh):
                if pend[0]: GLib.source_remove(pend[0])
                def go():
                    pend[0] = None; s_ = sc.get_value() / 100; m["area"] = [s_, int(mw * (1 - s_) * sx.get_value() / 100), int(mh * (1 - s_) * sy.get_value() / 100)]; commit(); return False
                pend[0] = GLib.timeout_add(250, go)
            for w_ in (sc, sx, sy): w_.connect("value-changed", on_area)
            row(card, "Picture size (to avoid a damaged part of the screen)", sc); row(card, "Picture position, left to right", sx); row(card, "Picture position, top to bottom", sy)
            b.pack_start(card, False, False, 0)
        if len(mons) > 1:
            row(b, "Mirror", btn(f"Show display 1 on every screen", lambda: self._xr(mons[1]["name"], "--same-as", mons[0]["name"])))
        cr = Gtk.Switch(); cr.set_active(conf_get().get("ctrl_r_rotates", True)); cr.connect("notify::active", lambda s_, _p: conf_set(ctrl_r_rotates=s_.get_active())); row(b, "Ctrl+R rotates the screen (Ctrl+Alt+R always does; applies at next login)", cr)
        row(b, "Rotate everything now", btn("Quarter turn (same as Ctrl+R)", lambda: subprocess.Popen(["/usr/lib/mercury/rotate", "next"])))
        return b
    def _xr(self, *a):
        r = sh(["xrandr", "--output", *a])
        if r.returncode: error(self.w, "That setting didn't work", r.stderr.strip())
    def _bright(self, n, v):
        if sh(f"brightnessctl set {int(v)}% >/dev/null 2>&1").returncode: sh(["xrandr", "--output", n, "--brightness", str(v / 100)])
    def sound(self):
        from trident import audio as AU
        b = page_box("Sound")
        def picker(kind, title, empty):
            devs = AU.devices(kind); c = Gtk.ComboBoxText()
            for d in devs: c.append(d["id"], d["label"])
            cur = next((d["id"] for d in devs if d["default"]), None)
            if cur: c.set_active_id(cur)
            c.connect("changed", lambda x: [AU.use(kind, d) for d in devs if d["id"] == x.get_active_id()])
            if devs: row(b, title, c)
            else: b.pack_start(Gtk.Label(label=empty, xalign=0), False, False, 0)
        def level(kind, title, top):
            st = AU.volume(kind)
            if st is None: return
            v = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, top, 1); v.set_size_request(320, -1); v.set_value(st[0]); v.connect("value-changed", lambda s_: AU.set_volume(kind, s_.get_value())); row(b, title, v)
            mu = Gtk.Switch(); mu.set_active(st[1]); mu.connect("notify::active", lambda s_, _: AU.set_mute(kind, s_.get_active())); row(b, "Mute", mu)
        b.pack_start(section("Output", "Where sound plays. Switching moves anything already playing."), False, False, 0)
        picker("sink", "Output device", "No speakers or headphones were found. Check the device's settings below, or Device Manager.")
        level("sink", "Volume", 100)
        row(b, "Test", btn("Play a test sound", lambda: subprocess.Popen(["speaker-test", "-t", "sine", "-f", "440", "-l", "1", "-p", "1000"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)))
        b.pack_start(section("Input", "The microphone apps use. Switching moves anything already recording."), False, False, 0)
        picker("source", "Input device", "No microphone was found.")
        level("source", "Input volume", 150)
        cs = AU.cards()
        if cs:
            b.pack_start(section("Sound cards", "If a device is missing above, its card may be set to Off or to the wrong mode."), False, False, 0)
            for cd in cs:
                c = Gtk.ComboBoxText()
                for n, l in cd["profiles"]: c.append(n, l)
                c.set_active_id(cd["active"]); c.connect("changed", lambda x, n=cd["name"]: x.get_active_id() and (AU.set_profile(n, x.get_active_id()), GLib.timeout_add(600, lambda: (self.reload("sound"), False)[1])))
                row(b, cd["label"], c)
        self._mixer(b); return b
    def _mixer(self, b):
        """Volume mixer: one slider per app that is playing sound."""
        b.pack_start(section("Apps", "Each app's own volume, on top of the main volume."), False, False, 0)
        try: streams = json.loads(out(["pactl", "-f", "json", "list", "sink-inputs"]) or "[]")
        except ValueError: streams = []
        if not streams: b.pack_start(Gtk.Label(label="No apps are playing sound right now.", xalign=0), False, False, 0); return
        for st in streams:
            pr = st.get("properties", {}); name = pr.get("application.name") or pr.get("media.name") or "App"
            vols = [int(str(c.get("value_percent", "100%")).rstrip("%")) for c in (st.get("volume") or {}).values()] or [100]
            sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 150, 1); sc.set_size_request(280, -1); sc.set_value(max(vols)); sc.add_mark(100, Gtk.PositionType.BOTTOM, None)
            sc.connect("value-changed", lambda w, i=st["index"]: sh(["pactl", "set-sink-input-volume", str(i), f"{int(w.get_value())}%"]))
            mute = Gtk.ToggleButton(label="Mute"); mute.set_active(bool(st.get("mute"))); mute.connect("toggled", lambda w, i=st["index"]: sh(["pactl", "set-sink-input-mute", str(i), "1" if w.get_active() else "0"]))
            h = Gtk.Box(spacing=8); h.pack_start(sc, False, False, 0); h.pack_start(mute, False, False, 0); row(b, name, h)
    def _cleanup(self, b):
        """Free up space: the Trash, thumbnails, app caches nobody has used for a month, and downloaded update packages."""
        b.pack_start(section("Free up space", "Nothing in your folders is touched. The Trash is emptied only if you tick it."), False, False, 0)
        home = os.path.expanduser("~"); trash = os.path.join(home, ".local/share/Trash"); cache = os.path.join(home, ".cache")
        def size(path, older=0):
            n, cut = 0, time.time() - older * 86400
            for d, _ds, fs in os.walk(path):
                for f in fs:
                    try:
                        st = os.lstat(os.path.join(d, f))
                        if not older or st.st_atime < cut: n += st.st_blocks * 512
                    except OSError: pass
            return n
        ticks = {}; box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); b.pack_start(box, False, False, 0)
        msg = Gtk.Label(label="Measuring…", xalign=0); b.pack_start(msg, False, False, 0)
        def measure():
            got = {"trash": size(trash), "thumbs": size(os.path.join(cache, "thumbnails")), "cache": size(cache, older=30), "apt": size("/var/cache/apt/archives")}
            GLib.idle_add(show, got)
        def show(got):
            for k, label, on in (("trash", "Trash", False), ("thumbs", "Picture thumbnails", True), ("cache", "App caches not used in 30 days", True), ("apt", "Downloaded update packages (asks for your password)", True)):
                c = Gtk.CheckButton(label=f"{label}  ·  {human(got[k])}"); c.set_active(on and got[k] > 0); c.set_sensitive(got[k] > 0); ticks[k] = c; box.pack_start(c, False, False, 0)
            msg.set_text(""); box.show_all(); return False
        def clean():
            pick = [k for k, c in ticks.items() if c.get_active()]
            if not pick: return msg.set_text("Tick something to clean up.")
            if "trash" in pick and not confirm(self.w, "Empty the Trash?", "Everything in the Trash is deleted for good.", "Empty and clean up"): return
            def work():
                def rm_in(path, older=0):
                    cut = time.time() - older * 86400
                    for d, ds, fs in os.walk(path, topdown=False):
                        for f in fs:
                            p = os.path.join(d, f)
                            try:
                                if not older or os.lstat(p).st_atime < cut: os.unlink(p)
                            except OSError: pass
                        if d != path:
                            try: os.rmdir(d)
                            except OSError: pass
                if "trash" in pick: rm_in(trash)
                if "thumbs" in pick: rm_in(os.path.join(cache, "thumbnails"))
                if "cache" in pick: rm_in(cache, older=30)
                GLib.idle_add(lambda: (self.reload("storage"), False)[1])
            if "apt" in pick: root(["apt-get", "clean"], self.w)
            threading.Thread(target=work, daemon=True).start(); msg.set_text("Cleaning up…")
        b.pack_start(btn("Clean up", clean), False, False, 0); threading.Thread(target=measure, daemon=True).start()
    def network(self):
        b = page_box("Network"); st = Gtk.Label(xalign=0, wrap=True, selectable=True); b.pack_start(st, False, False, 0); v, s = tree(["Network", "Signal", "Security", "In use"]); sc = scrolled(v); sc.set_size_request(-1, 320); b.pack_start(sc, False, False, 0); h = Gtk.Box(spacing=6); b.pack_start(h, False, False, 0)
        def load():
            def rd():
                wifi = []
                for l in out("nmcli -t -f SSID,SIGNAL,SECURITY,IN-USE device wifi list --rescan yes").splitlines():
                    f = re.split(r"(?<!\\):", l)
                    if len(f) >= 4 and f[0]: wifi.append([f[0].replace("\\:", ":"), f[1], f[2] or "Open", "Yes" if f[3] == "*" else ""])
                return wifi, out("nmcli -f DEVICE,TYPE,STATE,CONNECTION device | grep -v loopback; echo; nmcli -g IP4.ADDRESS,IP4.GATEWAY,IP4.DNS device show $(nmcli -t -f DEVICE,STATE device | awk -F: '$2==\"connected\"{print $1;exit}') 2>/dev/null")
            run_async(rd, lambda r: (s.clear(), [s.append(x) for x in r[0]], st.set_text(r[1] or "NetworkManager didn't report any devices.")))
        def connect(ssid=None, sec=True):
            name = ssid or ask(self.w, "Custom network", "Network name:")
            if not name: return
            pw = ask(self.w, f"Connect to {name}", "Password (empty if it has none):", secret=True) if sec else ""
            if pw is None: return
            st.set_text(f"Connecting to {name}…"); a = ["nmcli", "device", "wifi", "connect", name] + (["password", pw] if pw else []) + (["hidden", "yes"] if not ssid else [])
            run_async(lambda: sh(a), lambda r: (st.set_text(r.stdout.strip() or r.stderr.strip()), r.returncode and error(self.w, f"Couldn't connect to {name}", r.stderr.strip()), load()))
        def sel():
            m, it = v.get_selection().get_selected(); return (m[it][0], m[it][2]) if it else None
        v.connect("row-activated", lambda *_: sel() and connect(sel()[0], sel()[1] != "Open"))
        for l, fn in (("Connect", lambda: sel() and connect(sel()[0], sel()[1] != "Open")), ("Custom network", lambda: connect()), ("Disconnect", lambda: sh("nmcli device disconnect $(nmcli -t -f DEVICE,TYPE,STATE device | awk -F: '$3==\"connected\" && $2==\"wifi\"{print $1;exit}')") and load()), ("Forget", lambda: sel() and sh(["nmcli", "connection", "delete", sel()[0]]) and load()), ("Scan", load), ("Test connection", lambda: run_async(lambda: out("mercury -c 'test connection'"), st.set_text))):
            h.pack_start(btn(l, fn), False, False, 0)
        wf = Gtk.Switch(); wf.set_active("enabled" in out("nmcli radio wifi")); wf.connect("notify::active", lambda s_, _: sh(["nmcli", "radio", "wifi", "on" if s_.get_active() else "off"])); row(b, "Wi-Fi", wf); load(); return b
    def bluetooth(self):
        b = page_box("Bluetooth"); ad = out("bluetoothctl list")
        if not ad: b.pack_start(Gtk.Label(label="No Bluetooth adapter was found. If your computer has one, check Device Manager for a driver or firmware problem.", xalign=0, wrap=True), False, False, 0)
        pw = Gtk.Switch(); pw.set_active("Powered: yes" in out("bluetoothctl show")); pw.connect("notify::active", lambda s, _: sh(f"rfkill unblock bluetooth; bluetoothctl power {'on' if s.get_active() else 'off'}")); row(b, "Bluetooth", pw); v, s = tree(["Device", "Address", "Paired", "Connected"]); sc = scrolled(v); sc.set_size_request(-1, 320); b.pack_start(sc, False, False, 0); note = Gtk.Label(xalign=0); b.pack_start(note, False, False, 0)
        def load():
            s.clear(); pair = out("bluetoothctl devices Paired"); conn = out("bluetoothctl devices Connected")
            for l in out("bluetoothctl devices").splitlines():
                m = re.match(r"Device (\S+) (.*)", l)
                if m: s.append([m.group(2), m.group(1), "Yes" if m.group(1) in pair else "", "Yes" if m.group(1) in conn else ""])
        def scan():
            note.set_text("Scanning for 10 seconds…"); run_async(lambda: sh("bluetoothctl --timeout 10 scan on"), lambda r: (note.set_text(""), load()))
        def act(*cmd):
            m, it = v.get_selection().get_selected()
            if it: run_async(lambda: sh(f"bluetoothctl {cmd[0]} {shlex.quote(m[it][1])}"), lambda r: (note.set_text(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()), load()))
        h = Gtk.Box(spacing=6); b.pack_start(h, False, False, 0)
        for l, fn in (("Scan", scan), ("Pair", lambda: act("pair")), ("Connect", lambda: act("connect")), ("Disconnect", lambda: act("disconnect")), ("Remove", lambda: act("remove"))): h.pack_start(btn(l, fn), False, False, 0)
        load(); return b
    def devices(self):
        b = page_box("Devices"); b.pack_start(btn("Open Device Manager", lambda: launch("trident-devices")), False, False, 0); v = Gtk.TextView(); v.set_editable(False); v.set_monospace(True); v.get_buffer().set_text(out("xinput list --name-only 2>/dev/null | sed 's/^/Input: /'; lsusb 2>/dev/null")); sc = scrolled(v); sc.set_size_request(-1, 360); b.pack_start(sc, False, False, 0); sp = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, -1, 1, .1); sp.set_size_request(280, -1); sp.set_value(0)
        sp.connect("value-changed", lambda s: [sh(["xinput", "set-prop", str(i), "libinput Accel Speed", f"{s.get_value():.1f}"]) for i in re.findall(r"id=(\d+).*slave\s+pointer", out("xinput list"))]); row(b, "Mouse speed", sp); rt = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 10, 60, 1); rt.set_size_request(280, -1); rt.set_value(25); rt.connect("value-changed", lambda s: sh(["xset", "r", "rate", "400", str(int(s.get_value()))])); row(b, "Keyboard repeat", rt); lay = Gtk.Entry(); lay.set_text(out("setxkbmap -query | awk '/layout/{print $2}'") or "us"); lay.set_width_chars(6); lay.connect("activate", lambda e: sh(["setxkbmap", e.get_text()])); row(b, "Keyboard layout (press Enter)", lay); return b
    def storage(self):
        b = page_box("Storage"); b.pack_start(btn("Open Disk Utility", lambda: launch("trident-disks")), False, False, 0)
        from trident import memstat as MS
        ex = Gtk.Switch(); ex.set_active(out("systemctl is-enabled mercury-excursion 2>/dev/null") == "enabled")
        ex.connect("state-set", lambda _s, v: (root(["systemctl", "enable" if v else "disable", "--now", "mercury-excursion"], self.w, done=lambda r: self.reload("storage")), False)[1])
        row(b, {"home": "Excursion: compressed memory. Home keeps up to your RAM's size again in a quarter of it (lz4)", "pro": "Excursion: compressed memory. Pro keeps up to 2x your RAM in half of it (zstd)", "ultimate": "Excursion: compressed memory. Ultimate keeps up to 3x your RAM in 60% of it (zstd)"}[LIC.tier()], ex)
        b.pack_start(Gtk.Label(label="\n".join(MS.summary()), xalign=0), False, False, 0)
        self._cleanup(b)
        import psutil
        for p in psutil.disk_partitions():
            if p.fstype in ("squashfs", "tmpfs", "overlay", "iso9660"): continue
            try: u = psutil.disk_usage(p.mountpoint)
            except OSError: continue
            bar = Gtk.ProgressBar(); bar.set_fraction(u.percent / 100); bar.set_text(f"{p.mountpoint} ({p.device}): {human(u.used)} used, {human(u.free)} free of {human(u.total)}"); bar.set_show_text(True); b.pack_start(bar, False, False, 0)
        row(b, "Temporary files", btn("Clean", lambda: info(self.w, "Cleaned", out("mercury -c 'clean temporary files'")))); return b
    def applications(self):
        b = page_box("Applications"); apps = [a for a in Gio.AppInfo.get_all() if a.should_show()]
        for label, types in (("Web browser", ("x-scheme-handler/http", "x-scheme-handler/https", "text/html")), ("Text files", ("text/plain",)), ("Images", ("image/png", "image/jpeg")), ("Videos", ("video/mp4", "video/x-matroska"))):
            c = Gtk.ComboBoxText(); opts = Gio.AppInfo.get_all_for_type(types[0]); [c.append(a.get_id(), a.get_display_name()) for a in opts]; d = Gio.AppInfo.get_default_for_type(types[0], False); d and c.set_active_id(d.get_id()); c.connect("changed", lambda x, ts=types, os_=opts: [next(a for a in os_ if a.get_id() == x.get_active_id()).set_as_default_for_type(t) for t in ts]); row(b, f"Default for {label}", c)
        b.pack_start(btn("Get more apps", lambda: launch("trident-store")), False, False, 0)
        from trident.apps.installer import apps_list
        b.pack_start(section("Installed apps", "Everything you installed, with its size. Opening a .deb, .rpm, .flatpak, .AppImage, .exe or .msi file installs it."), False, False, 0); b.pack_start(apps_list(self.w), False, False, 0); return b
    def accounts(self):
        b = page_box("Accounts"); me = pwd.getpwuid(os.getuid()); b.pack_start(text(f"Signed in as {me.pw_gecos.split(',')[0] or me.pw_name} ({me.pw_name})", 20), False, False, 0); b.pack_start(Gtk.Label(label="Groups: " + out("id -nG"), xalign=0, wrap=True), False, False, 0); row(b, "Your password", btn("Change", lambda: launch(["trident-terminal", "-e", "passwd"]) if False else self._passwd())); pic = Gtk.FileChooserButton(title="Choose a picture"); pic.connect("file-set", lambda c: shutil.copyfile(c.get_filename(), os.path.expanduser("~/.face"))); row(b, "Picture (shows on the lock screen)", pic)
        b.pack_start(text("Other accounts", 20, bold=True), False, False, 8)
        for p in pwd.getpwall():
            if 1000 <= p.pw_uid < 60000 and p.pw_name not in (me.pw_name, "oobe"): row(b, p.pw_name, btn("Remove", lambda n=p.pw_name: confirm(self.w, f"Remove {n}?", "Their home folder stays on this computer.", "Remove") and root(["deluser", n], self.w)))
        b.pack_start(btn("Add a user", self._adduser), False, False, 0); b.pack_start(text("Cinnabar", 20, bold=True), False, False, 8)
        f = os.path.expanduser("~/.config/mercury/cinnabar-session.json")
        try:
            with open(f) as fh: who = json.load(fh).get("name")
        except (OSError, ValueError): who = None
        b.pack_start(Gtk.Label(label=f"You're signed in to Cinnabar as {who}." if who else "Not signed in to Cinnabar. Signing in syncs Quicksilver and opens Docs, Sheets, Slides and Drive.", xalign=0, wrap=True), False, False, 0)
        if who: b.pack_start(btn("Sign out of Cinnabar on this computer", lambda: (os.remove(f), self.reload("accounts")) if confirm(self.w, "Sign out of Cinnabar?", "Mercury forgets the account. Quicksilver stays signed in until you sign out there.", "Sign out") else None), False, False, 0)
        else: b.pack_start(btn("Sign in or create an account", self._cinnabar), False, False, 0)
        return b
    def _cinnabar(self):
        from trident import cinnabar_signin
        w = Gtk.Window(title="Cinnabar", transient_for=self.w, modal=True); w.set_default_size(520, 640)
        def done(d): cinnabar_signin.save(d); w.destroy(); self.reload("accounts")
        try: w.add(cinnabar_signin.view(done)); w.show_all()
        except (ValueError, ImportError, GLib.Error) as e: w.destroy(); error(self.w, "Cinnabar sign-in isn't available", str(e))
    def _passwd(self):
        o_ = ask(self.w, "Change password", "Current password:", secret=True); n = o_ and ask(self.w, "Change password", "New password:", secret=True)
        if n:
            if n != ask(self.w, "Change password", "New password again:", secret=True): error(self.w, "Those didn't match."); return
            r = subprocess.run(["passwd"], input=f"{o_}\n{n}\n{n}\n", capture_output=True, text=True); info(self.w, "Password changed") if r.returncode == 0 else error(self.w, "It wasn't changed", (r.stderr or r.stdout).strip())
    def _adduser(self):
        n = ask(self.w, "Add a user", "Name:"); pw = n and ask(self.w, "Add a user", "Password:", secret=True)
        if pw:
            from mercury.accounts import username_from
            u = username_from(n); adm = confirm(self.w, f"Make {u} an administrator?", "Administrators can change the whole system. Cancel makes a normal account.", "Administrator"); q = shlex.quote
            if '\n' in pw: return error(self.w, "That password can't be used", "A password can't contain a line break.")
            root(f"useradd -m -s /bin/bash -c {q(n)} {q(u)} && chpasswd && usermod -aG audio,video,plugdev,netdev,bluetooth{',sudo' if adm else ''} {q(u)}", self.w, input=f"{u}:{pw}\n", done=lambda r: r.returncode == 0 and info(self.w, f"{u} was added."))
    def security(self):
        b = page_box("Security"); b.pack_start(Gtk.Label(label=out("mercury -c 'security status'"), xalign=0, wrap=True, selectable=True), False, False, 0); b.pack_start(btn("Password and Key Manager", lambda: launch("trident-keys")), False, False, 0); fw = Gtk.Switch(); fw.set_active(os.path.exists("/etc/ufw/ufw.conf") and "ENABLED=yes" in open("/etc/ufw/ufw.conf").read()); fw.connect("state-set", lambda s, v: (root(["ufw", "enable" if v else "disable"], self.w), False)[1]); row(b, "Firewall", fw); t = Gtk.SpinButton.new_with_range(0, 120, 1); t.set_value(int(conf_get().get("lock_minutes", 10))); t.connect("value-changed", lambda s: (conf_set(lock_minutes=int(s.get_value())), sh(["xset", "s", str(int(s.get_value()) * 60)]))); row(b, "Lock after (minutes, 0 is never)", t); row(b, "Lock now", btn("Lock", lambda: launch("dm-tool lock"))); b.pack_start(btn("Audit log", lambda: launch("trident-logs")), False, False, 0); return b
    def privacy(self):
        b = page_box("Privacy", "Mercury sends no telemetry, and it doesn't phone home. These are the traces on this computer."); rec = os.path.expanduser("~/.local/share/recently-used.xbel"); row(b, "Recent files list", btn("Clear", lambda: (os.path.exists(rec) and os.unlink(rec), info(self.w, "Cleared"))));
        row(b, "Thumbnails", btn("Clear", lambda: (shutil.rmtree(os.path.expanduser("~/.cache/thumbnails"), ignore_errors=True), info(self.w, "Cleared")))); row(b, "Mercury command history", btn("Clear", lambda: (os.path.exists(os.path.expanduser("~/.local/state/mercury/history")) and os.unlink(os.path.expanduser("~/.local/state/mercury/history")), info(self.w, "Cleared")))); row(b, "Recently used apps", btn("Clear", lambda: (os.path.exists(os.path.expanduser("~/.local/state/mercury/app-usage.json")) and os.unlink(os.path.expanduser("~/.local/state/mercury/app-usage.json")), info(self.w, "Cleared")))); return b
    def accessibility(self):
        b = page_box("Accessibility", "Applies to new windows right away."); sz = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 9, 24, 1); sz.set_size_request(280, -1); sz.set_value(11); sz.connect("value-changed", lambda s: self._gtk("gtk-font-name", f"Mercury UI {int(s.get_value())}")); row(b, "Text size", sz); hc = Gtk.Switch(); hc.connect("notify::active", lambda s, _: (self._gtk("gtk-theme-name", "HighContrastInverse" if s.get_active() else "Trident"), AQ.save(increase_contrast=s.get_active()))); row(b, "High contrast (solid surfaces with white outlines)", hc); cur = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 16, 96, 8); cur.set_size_request(280, -1); cur.set_value(24); cur.connect("value-changed", lambda s: self._gtk("gtk-cursor-theme-size", str(int(s.get_value())))); row(b, "Pointer size", cur); ani = Gtk.Switch(); ani.set_active(True); ani.connect("notify::active", lambda s, _: (self._gtk("gtk-enable-animations", "true" if s.get_active() else "false"), AQ.save(reduce_motion=not s.get_active()))); row(b, "Animations (off: no wobble, genie or falling pieces from next sign-in)", ani)
        cur = AQ.settings()
        for k, lbl in (("reduce_transparency", "Reduce transparency (glass becomes frosted and mostly solid)"),):
            sw = Gtk.Switch(); sw.set_active(bool(cur.get(k))); sw.connect("state-set", lambda _s, v, k=k: (AQ.save(**{k: v}), False)[1]); row(b, lbl, sw)
        row(b, "Screen reader", btn("Install and start Orca", lambda: self._orca())); row(b, "Sticky keys", btn("Toggle", lambda: sh("xkbset sticky || true"))); return b
    def _orca(self):
        if shutil.which("orca"): launch("orca"); return
        root(["apt-get", "install", "-y", "orca"], self.w, done=lambda r: r.returncode == 0 and shutil.which("orca") and launch("orca"))
    def power(self):
        b = page_box("Power"); bat = out("cat /sys/class/power_supply/BAT*/capacity 2>/dev/null | head -1"); b.pack_start(Gtk.Label(label=(f"Battery: {bat}%, {out('cat /sys/class/power_supply/BAT*/status | head -1')}" if bat else "This computer has no battery."), xalign=0), False, False, 0); sc = Gtk.SpinButton.new_with_range(0, 240, 5); m = re.search(r"Standby: (\d+)", out("xset q")); sc.set_value(int(m.group(1)) // 60 if m else 15); sc.connect("value-changed", lambda s: sh(["xset", "dpms", str(int(s.get_value()) * 60), str(int(s.get_value()) * 60), str(int(s.get_value()) * 60)])); row(b, "Turn off the screen after (minutes)", sc)
        sl = Gtk.SpinButton.new_with_range(0, 480, 15); sl.set_value(0); sl.connect("value-changed", lambda s: root(f"mkdir -p /etc/systemd/logind.conf.d; printf '[Login]\\nIdleAction={'suspend' if s.get_value() else 'ignore'}\\nIdleActionSec={int(s.get_value())}min\\n' > /etc/systemd/logind.conf.d/mercury.conf; systemctl kill -s HUP systemd-logind", self.w)); row(b, "Sleep after (minutes, 0 is never)", sl)
        for lbl, cmd in (("Sleep", "systemctl suspend"), ("Hibernate", "systemctl hibernate"), ("Restart", "systemctl reboot"), ("Shut down", "systemctl poweroff")): row(b, lbl, btn(lbl, lambda c=cmd: confirm(self.w, f"{c.split()[1].capitalize()} now?", "Save your work first.", "OK") and launch(c)))
        return b
    def updates(self):
        b = page_box("Updates", "A restore point is made first. Hermes is pinned, so an update can't replace the kernel."); v = Gtk.TextView(); v.set_editable(False); v.set_monospace(True); sc = scrolled(v); sc.set_size_request(-1, 400); h = Gtk.Box(spacing=6); b.pack_start(h, False, False, 0); b.pack_start(sc, False, False, 0)
        def chk(): v.get_buffer().set_text("Checking…"); root("/usr/lib/mercury/cinnabar-update check 2>&1; apt-get update -qq; apt list --upgradable 2>/dev/null | tail -n +2", self.w, done=lambda r: v.get_buffer().set_text(r.stdout.strip() or "Everything is up to date."))
        def go(): v.get_buffer().set_text("Installing. Keep the computer on…"); root(["mercury", "-c", "update system"], self.w, done=lambda r: v.get_buffer().set_text(r.stdout[-5000:]))
        h.pack_start(btn("Check for updates", chk), False, False, 0); h.pack_start(btn("Install updates", go), False, False, 0); return b
    def assistant(self):
        """Mercury Assistant's personality and voice (also picked in setup). The voice is Piper, offline on this computer."""
        from trident import voice as V
        b = page_box("Mercury Assistant", "It runs on this computer, even offline. Ask with Mercury+A, Spotlight, or by typing a sentence in Terminal."); c = V.conf()
        pc = Gtk.ComboBoxText()
        for k, (n, d) in V.PERSONALITIES.items(): pc.append(k, f"{n}: {d}")
        pc.set_active_id(c.get("personality", "friendly")); pc.connect("changed", lambda w: V.save(personality=w.get_active_id())); row(b, "Personality", pc)
        vc = Gtk.ComboBoxText()
        for v in V.available(): vc.append(v, V.VOICES[v])
        vc.append("off", "No voice"); vc.set_active_id(c.get("voice", "off") if c.get("voice") in V.available() else "off"); vc.connect("changed", lambda w: V.save(voice=w.get_active_id())); row(b, "Voice", vc)
        state = {}
        def hear(): V.stop(state.get("p")); state["p"] = V.speak("Hi, I'm Mercury Assistant. This is how I sound.", vc.get_active_id())
        row(b, "Hear the voice", btn("Play", hear))
        if not V.available(): b.pack_start(Gtk.Label(label="Voices aren't installed on this copy of Mercury.", xalign=0), False, False, 0)
        return b
    def activation(self):
        from trident import license as LIC
        ed = open("/etc/mercury/edition").read().strip() if os.path.exists("/etc/mercury/edition") else "Mercury 1 Home"; t = LIC.tier(); pk = LIC.PERKS[t]
        b = page_box("Activation", "Home is free. A Pro or Ultimate key upgrades this PC; the key picks the edition."); row(b, "Edition", Gtk.Label(label=ed, selectable=True))
        row(b, "Unlocked now", Gtk.Label(label=f"Assistant {pk['model']} model  ·  Excursion ×{pk['excursion']}  ·  {pk['desks']} desks" + ("  ·  Screen recording  ·  Sandbox" if t != "home" else "") + ("  ·  Instant Replay" if t == "ultimate" else "")))
        e = Gtk.Entry(); e.set_placeholder_text("XXXX-XXXX-XXXX"); e.set_max_length(14); e.set_width_chars(18); msg = Gtk.Label(xalign=0, wrap=True)
        def go():
            if len(LIC.normalize(e.get_text())) != 12: msg.set_text("A key has 12 letters and numbers."); return
            msg.set_text("Checking…")
            def work(): return subprocess.run(["pkexec", "/usr/lib/mercury/activate"], input=e.get_text() + "\n", capture_output=True, text=True)
            def fin(r):
                if r.returncode in (126, 127) and not r.stderr.strip(): msg.set_text("Cancelled. Nothing changed."); return
                if r.returncode: msg.set_text(r.stderr.strip() or "That didn't work."); return
                e.set_text(""); msg.set_text(f"Activated: {r.stdout.strip()}. Sign out and back in for everything to take effect.")
            threading.Thread(target=lambda: GLib.idle_add(fin, work()), daemon=True).start()
        h = Gtk.Box(spacing=8); h.pack_start(e, False, False, 0); h.pack_start(btn("Activate", go), False, False, 0); e.connect("activate", lambda *_: go()); row(b, "Product key", h); b.pack_start(msg, False, False, 0)
        b.pack_start(section("What each edition adds", "Windows apps work on every edition."), False, False, 0)
        lock = lambda need: "" if LIC.has(need) else f"  ({LIC.NEEDS[need].capitalize()})"
        sb = btn("Open Sandbox", lambda: launch("trident-sandbox")); sb.set_sensitive(LIC.has("sandbox")); row(b, "Sandbox: run an app in a throwaway copy of this PC that can't see your files" + lock("sandbox"), sb)
        rp = Gtk.Switch(); rp.set_sensitive(LIC.has("instant_replay")); rp.set_active(out("/usr/lib/mercury/instant-replay status") == "Instant Replay is on.")
        rp.connect("state-set", lambda _s, v: (launch(["/usr/lib/mercury/instant-replay", "on" if v else "off"]), False)[1]); row(b, "Instant Replay: Ctrl+Alt+Print saves the last 30 seconds of the screen" + lock("instant_replay"), rp)
        sr = Gtk.Label(label="Ctrl+Print" if LIC.has("screen_record") else "Pro"); row(b, "Screen recording" + lock("screen_record"), sr)
        return b
    def system(self):
        b = page_box("System information"); b.pack_start(Gtk.Picture() if False else Picture("emblem.png", 110), False, False, 0); ed = open("/etc/mercury/edition").read().strip() if os.path.exists("/etc/mercury/edition") else "Not set"; rows = [("Edition", ed), ("Release", "Mercury 1 Trident, Public Beta 1.1")] + DI.summary()
        for k, v in rows:
            r = Gtk.Box(spacing=12); r.pack_start(Gtk.Label(label=k + ":", xalign=0), False, False, 0); r.pack_start(Gtk.Label(label=v, xalign=0, selectable=True, wrap=True), False, False, 0); b.pack_start(r, False, False, 0)
        from trident import perf as PF
        d = PF.check(with_gl=False); h = Gtk.Label(xalign=0); h.set_markup("<b>Requirements</b>"); h.set_margin_top(12); b.pack_start(h, False, False, 0)
        verdict = "Meets the recommended specs" if d["meets_recommended"] else "Meets the minimum specs" if d["meets_minimum"] else "Below the minimum specs"
        v = Gtk.Label(xalign=0, wrap=True); v.set_markup(f"{verdict}" + "".join(f"\n<span foreground='#a9adb7'>{GLib.markup_escape_text(x)}</span>" for x in d["problems"] + d["below_recommended"])); b.pack_start(v, False, False, 0)
        for title, spec in (("Minimum", PF.MINIMUM), ("Recommended", PF.RECOMMENDED)):
            t = Gtk.Label(xalign=0, wrap=True, selectable=True); t.set_markup(f"<b>{title}</b>\n" + "\n".join(f"{k.upper() if k in ('cpu', 'ram', 'gpu') else k.capitalize()}: {GLib.markup_escape_text(x)}" for k, x in spec.items())); b.pack_start(t, False, False, 0)
        n = Gtk.Entry(); n.set_text(os.uname().nodename); n.connect("activate", lambda e: root(["hostnamectl", "set-hostname", e.get_text()], self.w)); row(b, "Computer name (press Enter)", n); return b
    def datetime(self):
        b = page_box("Date & Time", "Changes need your password once.")
        cur = out("timedatectl show -p Timezone --value") or "UTC"; zones = out("timedatectl list-timezones").split("\n")
        now = Gtk.Label(xalign=0); b.pack_start(now, False, False, 0)
        def tick():
            import datetime as dt
            now.set_markup(f"<span size='x-large'>{dt.datetime.now().strftime('%-I:%M %p  ·  %A, %B %-d, %Y')}</span>\n<span foreground='#a9adb7'>Time zone: {GLib.markup_escape_text(out('timedatectl show -p Timezone --value') or 'UTC')}</span>"); return True
        tick(); GLib.timeout_add_seconds(5, tick)
        e = Gtk.Entry(); e.set_text(cur); e.set_width_chars(28); st = Gtk.ListStore(str); [st.append([z]) for z in zones if z]; c = Gtk.EntryCompletion(); c.set_model(st); c.set_text_column(0); c.set_minimum_key_length(1)
        c.set_match_func(lambda comp, key, it: key.lower().replace(" ", "_") in st[it][0].lower()); e.set_completion(c)
        def set_tz(*_):
            z = e.get_text().strip()
            if z not in zones: error(self.w, "That isn't a time zone I know.", "Start typing a city, like Chicago or Berlin, and pick from the list."); return
            root(["timedatectl", "set-timezone", z], self.w, done=lambda r: tick())
        ap = btn("Set", set_tz); hb = Gtk.Box(spacing=8); hb.pack_start(e, False, False, 0); hb.pack_start(ap, False, False, 0); e.connect("activate", set_tz); c.connect("match-selected", lambda *_: (GLib.idle_add(set_tz), False)[1]); row(b, "Time zone", hb)
        ntp = Gtk.Switch(); ntp.set_active(out("timedatectl show -p NTP --value") == "yes")
        ntp.connect("state-set", lambda s_, v: (root(["timedatectl", "set-ntp", "true" if v else "false"], self.w, done=lambda r: tick()), False)[1]); row(b, "Set time automatically (internet time servers)", ntp)
        auto = Gtk.Switch(); auto.set_active(out("systemctl is-enabled mercury-tz-auto.timer 2>/dev/null") == "enabled")
        auto.connect("state-set", lambda s_, v: (root(["sh", "-c", "systemctl enable --now mercury-tz-auto.timer && systemctl start mercury-tz-auto.service" if v else "systemctl disable --now mercury-tz-auto.timer"], self.w, done=lambda r: tick()), False)[1])
        row(b, "Set time zone automatically (asks ipapi.co which zone your internet address is in)", auto)
        return b
    def recovery(self):
        b = page_box("Recovery", "Your personal files aren't touched.")
        def bootmenu():
            r = sh(["sudo", "-n", "/usr/lib/mercury/boot-menu-once"])
            info(self.w, "The boot menu will show at the next restart.", "It lists Mercury's modes, Recovery, Safe boot and any other systems on this computer's drives. After that one restart it hides again.") if r.returncode == 0 else error(self.w, "That didn't work", (r.stderr or r.stdout).strip())
        from trident import systems as SY
        for num, name in SY.others():
            row(b, f"{name} (on this PC)", btn(f"Restart into {name}", lambda n=num, nm=name: confirm(self.w, f"Restart into {nm}?", "Apps will close. Unsaved work will be lost. The restart after that comes back to Mercury.", "Restart") and (lambda e: e and error(self.w, "That didn't work", e))(SY.restart_into(n))))
        row(b, "Boot menu (Merloader)", btn("Show boot menu at next restart", bootmenu)); b.pack_start(btn("Open Recovery Utility", lambda: launch("trident-recovery")), False, False, 0); b.pack_start(btn("Backup Utility", lambda: launch("trident-backup")), False, False, 0)
        row(b, "Undo the last system update: settings and packages go back to the restore point made just before it", btn("Revert last update…", self._revert))
        row(b, "Erase All Content and Settings: removes every account and its files, then restarts into setup like a new computer", btn("Erase…", self._erase)); return b
    def _revert(self):
        if confirm(self.w, "Revert the last update?", "System settings and packages go back to how they were before the last update. Personal files aren't touched. Apps installed since then are removed.", "Revert"):
            root(["sh", "-c", "echo yes | /usr/bin/mercury -c 'revert last update'"], self.w, done=lambda r: r.returncode == 0 and info(self.w, "Update reverted", "Restart to finish."))
    def _erase(self):
        if ask(self.w, "Erase All Content and Settings?", "Every account on this computer and everything in them is erased, then it restarts into setup. Mercury and apps installed for everyone stay. Back up with Time Machine first.\n\nType ERASE to continue:") == "ERASE":
            root(["/usr/lib/mercury/factory-reset", "ERASE"], self.w)
    def timemachine(self):
        b = page_box("Time Machine", "Backs up your home folder every hour to a disk you choose. Keeps hourly backups for a day, daily for a month and weekly after that. Unchanged files take no extra space.")
        try: st = json.loads(out(["mercury-timemachine", "status"]) or "{}")
        except ValueError: st = {}
        conf = os.path.expanduser("~/.config/mercury/timemachine.json")
        def save(**kw):
            c = {**{k: st.get(k) for k in ("dest", "auto")}, **kw}; os.makedirs(os.path.dirname(conf), exist_ok=True)
            with open(conf, "w") as f: json.dump(c, f)
        def choose():
            d = Gtk.FileChooserDialog(title="Choose a backup disk or folder", transient_for=self.w, action=Gtk.FileChooserAction.SELECT_FOLDER); d.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Use for backups", Gtk.ResponseType.OK)
            if os.path.isdir("/media"): d.set_current_folder("/media")
            if d.run() == Gtk.ResponseType.OK: save(dest=d.get_filename())
            d.destroy(); self.reload("timemachine")
        row(b, f"Backup disk: {st['dest']}" + ("" if st.get("connected") else " (not connected)") if st.get("dest") else "No backup disk chosen", btn("Choose disk…", choose))
        auto = Gtk.Switch(); auto.set_active(bool(st.get("auto"))); auto.set_sensitive(bool(st.get("dest")))
        def toggle(_s, v): save(auto=v); sh(["systemctl", "--user", "enable" if v else "disable", "--now", "mercury-timemachine.timer"]); return False
        auto.connect("state-set", toggle); row(b, "Back up automatically every hour", auto)
        def now():
            n.set_sensitive(False); n.set_label("Backing up…")
            run_async(lambda: sh(["mercury-timemachine", "backup"]), lambda r: (error(self.w, "The backup didn't finish", r.stderr.strip()) if r.returncode else None, self.reload("timemachine")), lambda e: error(self.w, "The backup didn't finish", str(e)))
        n = btn("Back Up Now", now); n.set_sensitive(bool(st.get("connected"))); b.pack_start(n, False, False, 0)
        snaps = st.get("snapshots") or []
        b.pack_start(text(f"Backups ({len(snaps)})" if snaps else ("No backups yet." if st.get("connected") else ""), 20, bold=True), False, False, 8)
        fb = Gtk.FlowBox(); fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_max_children_per_line(4); fb.set_homogeneous(True); b.pack_start(fb, False, False, 0)
        def nice(n):
            t = time.strptime(n, "%Y-%m-%d-%H%M%S"); return time.strftime("%a %d %b %Y\n%H:%M", t)
        def path(n): return os.path.join(st["dest"], "Mercury Backups", f"{os.uname().nodename}-{pwd.getpwuid(os.getuid()).pw_name}", n)
        def restore(n):
            if confirm(self.w, f"Restore everything from {nice(n).replace(chr(10), ' ')}?", "Files come back as they were then. Anything they would replace is moved to \"Replaced by Time Machine\" in your home folder first. Nothing is deleted.", "Restore"):
                run_async(lambda: sh(["mercury-timemachine", "restore", n]), lambda r: (error if r.returncode else info)(self.w, "Restore finished" if not r.returncode else "The restore didn't finish", (r.stdout or r.stderr).strip()), lambda e: error(self.w, "The restore didn't finish", str(e)))
        for n_ in reversed(snaps[-48:]):
            t = Gtk.Button(label=nice(n_)); t.get_style_context().add_class("tile"); t.connect("clicked", lambda _b, n_=n_: launch(["trident-files", path(n_)]))
            t.connect("button-press-event", lambda w_, e, n_=n_: e.button == 3 and popup(e, [("Browse this backup", lambda: launch(["trident-files", path(n_)])), ("Restore everything from it…", lambda: restore(n_))], w_))
            t.set_tooltip_text("Click to browse. Right-click to restore."); fb.add(t)
        return b
    def developer(self):
        b = page_box("Developer settings"); ssh = Gtk.Switch(); ssh.set_active(out("systemctl is-enabled ssh 2>/dev/null") == "enabled"); ssh.connect("state-set", lambda s, v: (root(("apt-get install -y openssh-server; " if not shutil.which("sshd") else "") + f"systemctl {'enable --now' if v else 'disable --now'} ssh; " + ("ufw limit 22/tcp" if v else "ufw delete limit 22/tcp"), self.w), False)[1]); row(b, "SSH server", ssh); lg = Gtk.Switch(); lg.connect("state-set", lambda s, v: (root(f"sysctl -w kernel.printk='{7 if v else 4} 4 1 7'", self.w), False)[1]); row(b, "Verbose kernel logging", lg); core = Gtk.Switch(); core.connect("state-set", lambda s, v: (sh(f"ulimit -c {'unlimited' if v else 0}"), False)[1])
        for l, c in (("hCommander", "trident-hcommander"), ("cCommander", "trident-ccommander"), ("Log Viewer", "trident-logs"), ("Mercury documentation", "xdg-open /usr/share/doc/mercury"), ("Simulate install (nothing is changed)", "python3 -m trident.oobe simulate")): row(b, l, btn("Open", lambda c=c: launch(c)))
        b.pack_start(Gtk.Label(label=f"Hermes: {hermes.proc_read('version', 'not running').splitlines()[0] if hermes.proc_read('version') else 'not running'}", xalign=0), False, False, 0); return b
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--page", default="personalization"); ap.add_argument("--solo", action="store_true"); a = ap.parse_args(); S(a.page, a.solo); Gtk.main()
if __name__ == "__main__": main()
