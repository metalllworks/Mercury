#!/usr/bin/env python3
"""The lock screen (Lock screen (GUI).png). A real LightDM greeter: sign-in goes through PAM, never through this code."""
import datetime, grp, math, os, pwd, subprocess, sys
from trident.ui import *
gi.require_version("LightDM", "1")
from gi.repository import LightDM
HIDDEN = {"oobe", "lightdm", "root"}  # system accounts never belong on the lock screen
class Circle(Gtk.DrawingArea):
    def __init__(self, size, letter=None, plus=False, picture=None):
        super().__init__(); self.d, self.letter, self.plus = size, letter, plus; self.pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(picture, size, size, False) if picture and os.path.exists(picture) else None; self.set_size_request(size, size); self.connect("draw", self.draw)
    def draw(self, w, cr):
        d = self.d; r = d / 2; lw = max(1.5, d * .008); cr.arc(r, r, r - lw, 0, 2 * math.pi); cr.set_source_rgba(.09, .09, .11, .45); cr.fill_preserve()
        g = cairo.RadialGradient(r * .6, r * .3, 0, r * .6, r * .3, r * 1.2); g.add_color_stop_rgba(0, 1, 1, 1, .22); g.add_color_stop_rgba(1, 1, 1, 1, 0); cr.set_source(g); cr.fill_preserve(); cr.set_source_rgba(1, 1, 1, .35); cr.set_line_width(lw); cr.stroke()
        if self.pb: cr.save(); cr.arc(r, r, r - lw * 1.6, 0, 2 * math.pi); cr.clip(); Gdk.cairo_set_source_pixbuf(cr, self.pb, 0, 0); cr.paint(); cr.restore()
        elif self.plus: cr.set_line_width(d * .036); cr.move_to(r, r * .8); cr.line_to(r, r * 1.2); cr.move_to(r * .8, r); cr.line_to(r * 1.2, r); cr.stroke()
        elif self.letter:
            lay = w.create_pango_layout(self.letter); lay.set_font_description(Pango.FontDescription(f"Mercury UI Bold {int(d * .34)}")); tw, th = lay.get_pixel_size(); cr.move_to(r - tw / 2, r - th / 2); PangoCairo.show_layout(cr, lay)
class Greeter(Gtk.Window):
    def __init__(self):
        super().__init__(); self.W, self.H, self.S = screen_scale(); self.set_default_size(self.W, self.H); self.set_decorated(False); self.fullscreen(); apply_css(); self.get_screen().get_root_window().set_cursor(Gdk.Cursor.new_from_name(self.get_display(), "default"))
        self.stage = Stage(Background("background-blur.png")); self.add(self.stage); self.gr = LightDM.Greeter(); self.gr.connect("show-prompt", self.on_prompt); self.gr.connect("show-message", self.on_message); self.gr.connect("authentication-complete", self.on_auth)
        try: self.gr.connect_to_daemon_sync()
        except GLib.Error as e: print("no daemon:", e, file=sys.stderr)
        self.sel = None; self.password_pending = None; device_info_panel(self.stage, self.S, extra=self.power_items()); self.draw_static(); GLib.timeout_add_seconds(1, self.tick); self.tick(); self.connect("key-press-event", self.on_key); on_screen_change(self, self.relayout)
    def T(self, s, size, **k): return text(s, size, S=self.S, **k)
    def users(self):
        try: lst = LightDM.UserList.get_instance().get_users()
        except Exception: lst = []
        return [dict(name=u.get_name(), display=u.get_display_name() or u.get_name(), image=u.get_image()) for u in lst if u.get_name() not in HIDDEN] or [dict(name=p.pw_name, display=(p.pw_gecos.split(",")[0] or p.pw_name), image=None) for p in pwd.getpwall() if 1000 <= p.pw_uid < 60000 and p.pw_name not in HIDDEN]
    def draw_static(self):
        S = self.S; self.clock = Gtk.Label(); self.date = Gtk.Label(); self.clock.set_xalign(1); self.date.set_xalign(1); self.stage.put(self.clock, 1000, 815); self.stage.put(self.date, 1000, 968); self.clock.set_size_request(int(880 * S), -1); self.date.set_size_request(int(883 * S), -1)
        x = 39; add = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=int(14 * S)); add.pack_start(self.T("Add User", 26, align="center"), False, False, 0); add.pack_start(Circle(int(212 * S), plus=True), False, False, 0); self.stage.put(clickable(add, self.add_user), x, 767); x += 250
        for u in self.users():
            b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=int(14 * S)); b.pack_start(self.T(u["display"], 26, align="center"), False, False, 0); b.pack_start(Circle(int(212 * S), letter=u["display"][:1].upper(), picture=u["image"]), False, False, 0); self.stage.put(clickable(b, lambda u=u: self.select(u)), x, 767); x += 250
    def power_items(self): return [("Restart", lambda: self.safe(LightDM.restart)), ("Shut down", lambda: self.safe(LightDM.shutdown))]
    def safe(self, fn):
        try: fn()
        except GLib.Error as e: self.say(e.message)
    def tick(self):
        n = datetime.datetime.now(); S = self.S
        self.clock.set_markup(f'<span font_family="Mercury UI" font_size="{int(134 * S * pt() * 1024)}" weight="bold" foreground="white">{time_text(n)}</span>'); self.date.set_markup(date_markup(n, 46, S)); return True
    def select(self, u):
        self.sel = u; S = self.S
        for w in getattr(self, "form", []): self.stage.fixed.remove(w)
        self.pw = Gtk.Entry(); self.pw.set_visibility(False); self.pw.set_placeholder_text(f"Password for {u['display']}"); self.pw.get_style_context().add_class("keybox"); self.pw.set_size_request(int(620 * S), int(76 * S)); self.pw.set_alignment(.5); self.pw.connect("activate", lambda *_: self.submit())
        self.msg = self.T("", 26, width=900); self.form = [self.stage.put(self.pw, 39, 660), self.stage.put(self.msg, 39, 610)]; self.pw.grab_focus(); self.password_pending = None; self.prompted = False
        try: self.gr.authenticate(u["name"])
        except GLib.Error as e: self.say(e.message)
    def submit(self):
        if self.sel is None: return
        v = self.pw.get_text(); self.say("Signing in…")
        try:
            if self.gr.get_is_authenticated(): self.start()
            elif self.gr.get_in_authentication() and self.prompted: self.prompted = False; self.gr.respond(v)
            elif self.gr.get_in_authentication(): self.password_pending = v   # typed before PAM asked: answer when it does
            else: self.gr.authenticate(self.sel["name"]); self.password_pending = v
        except GLib.Error as e: self.say(e.message)
    def say(self, m): 
        if hasattr(self, "msg"): self.msg.set_markup(f'<span font_family="Mercury UI" font_size="{int(26 * self.S * pt() * 1024)}" foreground="white"><b>{markup_escape(m)}</b></span>')
    def on_prompt(self, g, t, ty):
        if self.password_pending is not None: v, self.password_pending = self.password_pending, None; g.respond(v)
        else: self.prompted = True
    def on_message(self, g, t, ty): self.say(t)
    def on_auth(self, g):
        if g.get_is_authenticated(): self.start()
        else:
            self.say("That password isn't right."); self.pw.set_text(""); self.pw.grab_focus(); self.prompted = False; g.authenticate(self.sel["name"])
    def start(self):
        try: self.gr.start_session_sync("trident")
        except GLib.Error as e: self.say("Mercury couldn't start your session: " + e.message)
    def add_user(self):
        """Add User opens the account part of setup. New accounts here aren't administrators."""
        self.hide(); subprocess.call(["python3", "-m", "trident.oobe", "adduser"]); self.show_all(); self.stage.clear(); device_info_panel(self.stage, self.S, extra=self.power_items()); self.draw_static(); self.tick()
    def relayout(self):
        self.W, self.H, self.S = screen_scale(); self.stage.S = self.S; self.resize(self.W, self.H); self.stage.bg.cache = None
        self.stage.clear(); self.form = []; self.sel = None; device_info_panel(self.stage, self.S, extra=self.power_items()); self.draw_static(); self.tick()
    def on_key(self, w, e):
        if is_rotate_key(e): rotate_next(); return True
        if e.keyval == Gdk.KEY_Escape and self.sel: 
            for x in self.form: self.stage.fixed.remove(x)
            self.form = []; self.sel = None
        elif e.keyval == Gdk.KEY_Return and not self.sel:
            us = self.users()
            if len(us) == 1: self.select(us[0])
        return False
def main(): w = Greeter(); w.connect("destroy", Gtk.main_quit); w.show_all(); Gtk.main()
if __name__ == "__main__": main()
