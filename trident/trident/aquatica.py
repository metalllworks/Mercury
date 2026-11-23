"""Aquatica: Trident's design language. Dark-tinted liquid glass on every surface.
One setting, glass (0 = solid, 100 = clearest), drives the tint, the blur behind and the outline.
Settings writes ~/.config/mercury/aquatica.json; every Trident process watches it and restyles live."""
import json, os, subprocess, time
from gi.repository import Gtk, Gdk, GdkPixbuf, Gio, GLib
from trident import perf as PF
CONF = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "mercury/aquatica.json")
DEFAULTS = {"glass": 65, "icon_color": "#ffffff", "accent": "#6e7079", "center_icons": False, "reduce_transparency": False, "increase_contrast": False, "reduce_motion": False}
def settings():
    s = dict(DEFAULTS)
    try:
        with open(CONF) as f: s.update(json.load(f))
    except (OSError, ValueError): pass
    s["glass"] = max(0, min(100, int(s.get("glass", 65)))); return s
def save(**kw):
    s = settings(); s.update(kw); os.makedirs(os.path.dirname(CONF), exist_ok=True)
    tmp = CONF + ".tmp"
    with open(tmp, "w") as f: json.dump(s, f)
    os.replace(tmp, CONF); apply_kwin_blur(s)
def tint_alpha(s=None):
    """Glass 100 shows the most of what's behind; 0 is a solid dark surface."""
    g = (s or settings())["glass"]; return round(0.92 - g / 100 * 0.56, 3)   # 0.92 nearly solid ... 0.36 clearest; the blur keeps text readable
def rgb(hexs):
    h = hexs.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def css(s=None):
    """Liquid Glass: clear, blurred glass (KWin does the blur) with a soft lensing highlight and a thin rim of light
    instead of painted shine bands; capsule strips and buttons, large radii, roomy controls."""
    s = s or settings(); a = tint_alpha(s); ar, ag, ab = rgb(s["accent"]); solid = max(a, .80); pa = round(min(.95, max(a + .2, .74)), 3)   # panels and dialogs hold text: denser than the strips
    tier = PF.current()
    if tier != "full": a = max(a, .86); pa = max(pa, .95)   # no blur behind: denser tint keeps text readable
    if tier == "lightweight": a = pa = solid = 1
    if s.get("reduce_transparency"): a = max(a, .94); pa = max(pa, .97); solid = max(solid, .97)   # frosted, mostly opaque
    hc = bool(s.get("increase_contrast"))
    if hc: a = pa = solid = 1
    # The only outline on glass is a one-pixel rim of light, brightest at the top-left and bottom-right corners: never a uniform stroke.
    rim = "border: 1px solid transparent;"
    rim_light = "box-shadow: inset 0 0 0 2px #ffffff;" if hc else "box-shadow: inset 1px 1px rgba(255,255,255,.42), inset -1px -1px rgba(255,255,255,.17);"   # inside the shape: shaped windows can't clip it
    glass = ("background-color: @aq_bg; background-image: radial-gradient(circle farthest-corner at 18% 0%, rgba(255,255,255,.13), rgba(255,255,255,0) 58%), "
             "linear-gradient(to bottom, rgba(255,255,255,.045), rgba(255,255,255,0) 40%, rgba(255,255,255,0) 75%, rgba(255,255,255,.035)); "
             + rim + rim_light)
    if hc: glass = "background-color: @aq_bg; background-image: none; " + rim + rim_light
    return f"""
@define-color aq_bg {"#000000" if hc else f"rgba(22,23,28,{a})"};
@define-color aq_solid rgba(24,25,30,{solid});
@define-color aq_panel rgba(24,25,30,{pa});
@define-color aq_edge rgba(255,255,255,.16);
@define-color aq_line rgba(255,255,255,.10);
@define-color aq_fill rgba(255,255,255,.08);
@define-color aq_fill2 rgba(255,255,255,.14);
@define-color aq_fg #f5f5f7;
@define-color aq_dim {"#ffffff" if hc else "rgba(235,235,245,.60)"};
@define-color aq_accent rgb({ar},{ag},{ab});
.aquatica, .aquatica.background, window.aquatica {{ {glass} color: @aq_fg; }}
{"* { transition-duration: 0s; }" if s.get("reduce_motion") else ""}
{"menu, .menu, .context-menu, popover, popover.background, tooltip, tooltip.background { border-radius: 0; }" if tier == "lightweight" and not Gdk.Screen.get_default().is_composited() else ""}
window.aquatica.aq-round, dialog.aquatica.aq-round, .aquatica.aq-round {{ background-color: transparent; background-image: none; box-shadow: none; border: none; }}
window.aquatica.aq-round > box {{ {glass} background-color: @aq_panel; border-radius: 24px; }}
.aquatica headerbar, .aquatica .titlebar {{ background: transparent; border: none; box-shadow: none; min-height: 44px; }}
.aquatica notebook, .aquatica notebook > stack, .aquatica notebook > header {{ background: transparent; border: none; }}
.aquatica notebook > header {{ padding: 10px 14px 4px 14px; }}
.aquatica notebook > header tabs {{ margin: 0; padding: 0; }}
.aquatica notebook > header tab {{ padding: 6px 14px; min-height: 0; border-radius: 999px; color: @aq_dim; margin: 2px 4px; border: 1px solid transparent; box-shadow: none; outline: none; }}
.aquatica notebook > header tab:checked {{ background-color: @aq_fill2; color: @aq_fg; border: 1px solid rgba(255,255,255,.18); box-shadow: none; }}
.aquatica treeview, .aquatica textview, .aquatica textview text, .aquatica list, .aquatica scrolledwindow, .aquatica viewport, .aquatica iconview {{ background-color: transparent; color: @aq_fg; }}
.aquatica treeview:selected, .aquatica list row:selected, .aquatica iconview:selected {{ background-color: alpha(@aq_accent, .85); color: #fff; }}
.aquatica treeview header button {{ background: transparent; border: none; border-bottom: 1px solid @aq_line; color: @aq_dim; }}
.aquatica entry, .aquatica spinbutton, .aquatica combobox button {{ background-color: @aq_fill; background-image: none; color: @aq_fg; border: 1px solid {"#ffffff" if hc else "transparent"}; border-radius: 12px; box-shadow: none; caret-color: @aq_accent; min-height: 34px; padding: 0 12px; }}
.aquatica entry:focus {{ border-color: alpha(@aq_accent, .9); box-shadow: 0 0 0 3px alpha(@aq_accent, .35); }}
.aquatica button {{ background-image: none; background-color: @aq_fill; color: @aq_fg; border: 1px solid {"#ffffff" if hc else "transparent"}; border-radius: 999px; box-shadow: none; text-shadow: none; padding: 7px 18px; min-height: 22px; }}
.aquatica button:hover {{ background-color: @aq_fill2; }}
.aquatica button:active, .aquatica button:checked {{ background-color: alpha(@aq_accent, .55); }}
.aquatica button.flat, .aquatica toolbar button, .aquatica button.image-button.flat {{ background-color: transparent; background-image: none; border-color: transparent; box-shadow: none; }}
.aquatica button.flat:hover {{ background-color: @aq_fill; }}
.aquatica toolbar, .aquatica .toolbar, .aquatica .inline-toolbar {{ background: transparent; border: none; }}
.aquatica scale trough, .aquatica progressbar trough {{ background-color: rgba(255,255,255,.14); border: none; border-radius: 999px; min-height: 6px; }}
.aquatica scale highlight, .aquatica progressbar progress {{ background-color: @aq_accent; border: none; border-radius: 999px; }}
.aquatica scale slider {{ background-color: #fff; border: none; border-radius: 999px; min-width: 24px; min-height: 24px; box-shadow: 0 1px 4px rgba(0,0,0,.45); }}
.aquatica separator {{ background-color: @aq_line; }}
.aquatica label {{ color: @aq_fg; }}
.aquatica .dim-label {{ color: @aq_dim; }}
.aquatica scrollbar {{ background: transparent; border: none; margin: 0 3px; }}
.aquatica treeview.view {{ padding-left: 8px; padding-right: 8px; }}
.aquatica scrollbar slider {{ background-color: rgba(255,255,255,.28); border-radius: 999px; min-width: 6px; min-height: 6px; border: none; }}
.aquatica switch {{ background-color: rgba(255,255,255,.16); border: none; border-radius: 999px; min-width: 48px; min-height: 28px; box-shadow: inset 0 1px rgba(0,0,0,.2); }}
.aquatica switch:checked {{ background-color: @aq_accent; }}
.aquatica switch slider {{ background-color: #fff; border-radius: 999px; border: none; min-width: 26px; min-height: 26px; margin: 1px; box-shadow: 0 1px 3px rgba(0,0,0,.4); }}
.aquatica stacksidebar, .aquatica stacksidebar list, .aquatica placessidebar, .aquatica .sidebar {{ background-color: rgba(255,255,255,.035); border: none; }}
.aquatica stacksidebar row, .aquatica placessidebar row {{ padding: 9px 14px; border-radius: 12px; margin: 2px 8px; }}
.aquatica stacksidebar row:selected, .aquatica placessidebar row:selected {{ background-color: @aq_fill2; color: @aq_fg; }}
menu, .menu, .context-menu, popover, popover.background, tooltip, tooltip.background {{ background-color: @aq_solid; background-image: radial-gradient(circle farthest-corner at 18% 0%, rgba(255,255,255,.12), rgba(255,255,255,0) 58%); color: @aq_fg; {rim} {rim_light} border-radius: 16px; padding: 5px; }}
menu menuitem {{ padding: 7px 14px; border-radius: 10px; }} menu menuitem:hover {{ background-color: @aq_accent; color: #fff; }}
tooltip {{ border-radius: 10px; padding: 4px 8px; }} tooltip * {{ color: @aq_fg; }}
.cc-tile {{ background-color: @aq_fill; background-image: none; border: 1px solid transparent; border-radius: 22px; padding: 12px 14px; color: @aq_fg; box-shadow: none; transition: background-color 160ms ease; }}
.cc-tile:hover {{ background-color: @aq_fill2; }}
.cc-tile:checked {{ background-color: @aq_accent; border-color: rgba(255,255,255,.28); }}
.cc-tile:checked label, .cc-tile:checked image {{ color: #fff; }}
.cc-row {{ background-color: rgba(255,255,255,.055); background-image: none; border: 1px solid transparent; border-radius: 20px; padding: 10px 16px; box-shadow: none; }}
.spot-entry {{ font-size: 22px; min-height: 52px; border-radius: 999px; padding: 0 20px; background-color: rgba(255,255,255,.07); }}
.aquatica entry.aq-search {{ border-radius: 999px; min-height: 40px; padding: 0 16px; font-size: 15px; background-color: rgba(255,255,255,.09); }}
window.aquatica button.aq-story {{ border-radius: 20px; padding: 10px; background-color: rgba(255,255,255,.06); background-image: radial-gradient(circle farthest-corner at 0% 0%, alpha(@aq_accent, .22), rgba(255,255,255,0) 70%); border: 1px solid transparent; box-shadow: none; }}
window.aquatica button.aq-story:hover {{ background-color: rgba(255,255,255,.10); }}
.aq-foot {{ border-top: 1px solid @aq_line; padding-top: 8px; }}
.aquatica list row {{ border-radius: 12px; transition: background-color 120ms ease; }}
.aquatica button, .aquatica entry, window.aquatica button.aq-btn {{ transition: background-color 140ms ease, border-color 140ms ease, box-shadow 140ms ease; }}
.aquatica button.suggested-action {{ background-color: @aq_accent; background-image: none; color: #fff; }}
.aquatica button.suggested-action:hover {{ background-color: shade(@aq_accent, 1.08); }}
.aquatica button.destructive-action {{ background-color: #ff453a; background-image: none; color: #fff; }}
window.aquatica button.aq-btn.lp-tile {{ border-radius: 20px; padding: 8px; background-color: transparent; background-image: none; border-color: transparent; box-shadow: none; }}
window.aquatica button.aq-btn.lp-tile:hover {{ background-color: @aq_fill; }}
.aquatica flowboxchild {{ padding: 0; background: transparent; }}
.aq-glass {{ {glass} border-radius: 24px; color: @aq_fg; }}
.aq-strip, .aq-panel {{ {glass} }}
.aq-panel {{ background-color: @aq_panel; }}
.aq-strip {{ border-radius: 999px; }}
window .aq-strip.aq-strip {{ border: 2px solid {"#ffffff" if hc else "rgba(214,218,224,.62)"}; }}
/* The bars: liquid glass. Almost clear with a very slight dark tint; light catches the top edge and pools at the bottom, like a real lens. */
window.aq-clear .aq-strip.aq-strip {{ background-color: rgba(8,9,12,{.94 if (hc or s.get("reduce_transparency")) else .70});
  background-image: linear-gradient(to bottom, rgba(255,255,255,.13), rgba(255,255,255,.03) 30%, rgba(255,255,255,0) 60%, rgba(255,255,255,.04));
  border: 1px solid rgba(255,255,255,.26);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.34), inset 0 -1px 0 rgba(255,255,255,.10), inset 0 0 10px rgba(255,255,255,.05); }}
/* The clock is a notch: the same glass, hanging from the top edge. Its top corners sit above the screen, so only the bottom is round. */
window .aq-strip.aq-strip.aq-notch {{ border-radius: 18px; }}
window.aq-clear label {{ text-shadow: 0 1px 3px rgba(0,0,0,.75); }}
window.aq-clear image {{ -gtk-icon-shadow: 0 1px 3px rgba(0,0,0,.75); }}
window.aquatica button.aq-field {{ background-color: rgba(0,0,0,.42); background-image: none; border: 1.5px solid rgba(214,218,224,.6); border-radius: 999px; padding: 0 14px; box-shadow: inset 0 1px 3px rgba(0,0,0,.5); transition: background-color 160ms ease, border-color 160ms ease; }}
window.aquatica button.aq-field:hover {{ background-color: rgba(255,255,255,.12); border-color: #ffffff; }}
window.aquatica button.aq-desk {{ background-color: transparent; background-image: none; border: 1.5px solid transparent; border-radius: 10px; padding: 0; min-width: 0; min-height: 0; box-shadow: none; transition: background-color 160ms ease, border-color 160ms ease; }}
window.aquatica button.aq-desk:hover {{ background-color: rgba(255,255,255,.12); }}
window.aquatica button.aq-desk.active {{ background-color: rgba(0,0,0,.45); border-color: rgba(214,218,224,.75); }}
.aquatica switch:checked {{ background-color: #ececf0; }} .aquatica switch:checked slider {{ background-color: #1c1c1e; }}
.aquatica scale highlight, .aquatica progressbar progress {{ background-color: #e6e6ea; }}
window.aq-round {{ border-radius: 24px; }}
window.aquatica.aq-solid, window.aquatica.aq-round.aq-solid, window.aq-clear.aq-solid {{ background-color: #15161b; background-image: none; }}
.aq-panel {{ border-radius: 24px; color: @aq_fg; }}
window.aquatica button.aq-btn, .aq-btn {{ background: transparent; background-image: none; border: none; box-shadow: none; padding: 0; margin: 0; border-radius: 999px; min-width: 0; min-height: 0; outline: none; }}
window.aquatica button.aq-btn:hover {{ background-color: rgba(255,255,255,.12); }}
window.aquatica button.aq-btn.active {{ background-color: rgba(255,255,255,.18); }}
window.aquatica button.aq-btn.aq-clock {{ border-radius: 12px; transition: background-color 220ms ease-out; }} window.aquatica button.aq-btn.aq-clock:hover {{ background-color: rgba(255,255,255,.07); }}
.aq-run {{ background-color: alpha(@aq_fg, .55); border-radius: 999px; }}
.aq-btn.active .aq-run {{ background-color: @aq_fg; }}
window.aquatica button.aq-ws, .aq-ws {{ background: transparent; border: none; box-shadow: none; padding: 0; border-radius: 999px; color: @aq_dim; min-width: 22px; min-height: 22px; font-size: 11px; }}
window.aquatica button.aq-ws:hover {{ background-color: rgba(255,255,255,.10); }}
window.aquatica button.aq-ws.active {{ background-color: rgba(255,255,255,.18); color: #fff; }}
"""
_providers = []
ONESHOT_MENUS = False   # set by the shell
def _menu_autoclose(m):
    """A menu closes the moment an item is chosen, before the item's action runs, so it never stays on screen over the
    window it opened (seen with the desktop's menu under KWin) or behind a dialog the action shows."""
    if getattr(m, "_aq_ac", False): return
    m._aq_ac = True
    for it in m.get_children():
        if isinstance(it, Gtk.MenuItem): it.connect_after("activate", lambda *_: m.popdown())
    # The shell builds a fresh menu for every right-click: destroy each one once it closes, so its window is really gone.
    if ONESHOT_MENUS and m.get_attach_widget() is None: m.connect("deactivate", lambda *_: GLib.timeout_add(400, lambda: (m.destroy(), False)[1]))
for _n in ("popup_at_pointer", "popup_at_widget", "popup_at_rect"):
    def _wrap(orig):
        def f(self, *a): _menu_autoclose(self); return orig(self, *a)
        return f
    setattr(Gtk.Menu, _n, _wrap(getattr(Gtk.Menu, _n)))
def install(screen=None):
    """Loads Aquatica into this process and restyles whenever Settings changes it. Returns the provider."""
    screen = screen or Gdk.Screen.get_default(); p = Gtk.CssProvider()
    try: p.load_from_data(css().encode())
    except GLib.Error: pass
    Gtk.StyleContext.add_provider_for_screen(screen, p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1); _providers.append(p)
    if len(_providers) == 1:
        watch(lambda: [q.load_from_data(css().encode()) for q in _providers])
        # every GtkDialog a Trident app opens becomes a rounded glass card (wrapping the two ways dialogs get shown)
        for meth in ("show_all", "run", "show"):
            orig = getattr(Gtk.Dialog, meth)
            def wrapped(self, *a, _o=orig):
                _glass_dialog(self); return _o(self, *a)
            setattr(Gtk.Dialog, meth, wrapped)
    return p
def _glass_dialog(dlg, *a):
    if getattr(dlg, "_aq", False) or dlg.get_realized(): return True
    dlg._aq = True; title = dlg.get_title(); dlg.set_decorated(False); glass_window(dlg, radius=24)
    ch = dlg.get_child()
    if ch is not None:   # the card fills the whole (transparent) window, with the padding inside it
        dlg.remove(ch); card = Gtk.Box(); card.get_style_context().add_class("aq-panel"); ch.set_border_width(18); card.pack_start(ch, True, True, 0); dlg.add(card); card.show()
        if title and not isinstance(dlg, Gtk.MessageDialog):
            t = Gtk.Label(); t.set_markup(f"<b>{GLib.markup_escape_text(title)}</b>"); t.set_xalign(0); t.set_margin_bottom(6); ch.pack_start(t, False, False, 0); ch.reorder_child(t, 0); t.show()
    return True
_listeners = []
def watch(fn):
    _listeners.append(fn)
    if len(_listeners) > 1: return
    os.makedirs(os.path.dirname(CONF), exist_ok=True); f = Gio.File.new_for_path(CONF)
    global _mon; _mon = f.monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
    pending = [False]
    def fire(*_):
        if pending[0]: return
        pending[0] = True
        def go():
            pending[0] = False
            for l in list(_listeners):
                try: l()
                except Exception as e: print("aquatica listener:", e)
            return False
        GLib.timeout_add(120, go)
    _mon.connect("changed", fire)
def motion():
    """False when Settings > Accessibility > Reduce motion is on."""
    return not settings().get("reduce_motion")
def fade_in(win, dy=0, ms=200, at=None):
    """A popup eases in: it fades up and, with dy, settles into place from dy pixels away. Needs a compositor for the fade; the slide works without."""
    if not motion(): return
    x, y = at or win.get_position(); t0 = time.monotonic(); comp = win.get_screen().is_composited()   # at: a window moved a moment ago still reports its old spot
    if comp: win.set_opacity(0)
    if dy: win.move(x, y + dy)
    def step():
        if not win.get_visible(): return False
        k = min(1, (time.monotonic() - t0) * 1000 / ms); e = 1 - (1 - k) ** 3
        if comp: win.set_opacity(e)
        if dy: win.move(x, y + int(dy * (1 - e)))
        return k < 1
    GLib.timeout_add(12, step)
def fade_out(win, done, dy=0, ms=150):
    """The reverse: fades and slides away, then calls done() (hide or destroy)."""
    if not motion() or not win.get_visible(): done(); return
    x, y = win.get_position(); t0 = time.monotonic(); comp = win.get_screen().is_composited()
    def step():
        k = min(1, (time.monotonic() - t0) * 1000 / ms); e = k * k
        if comp: win.set_opacity(1 - e)
        if dy: win.move(x, y + int(dy * e))
        if k >= 1:
            done()
            if comp: win.set_opacity(1)
            if dy: win.move(x, y)
            return False
        return True
    GLib.timeout_add(12, step)
def glass_window(win, radius=0, clear=False):
    """Makes a toplevel see-through with a blurred, tinted background (KWin's blur effect does the blur).
    With a radius the tint and the blur both follow rounded corners. clear is for the bars: see-through on every PC
    that has a compositor, and blurred wherever KWin runs."""
    tier = PF.current(); win.get_style_context().add_class("aquatica")
    if radius:
        # Always cut to the rounded shape (X Shape extension): if the compositor stops later, say while window settings change,
        # the see-through corners would otherwise turn into black boxes.
        win.get_style_context().add_class("aq-round"); win._aq_radius = radius
        win.connect("size-allocate", lambda w, a: _shape_rounded(w, a.width, a.height, radius))
    # Without a compositor see-through pixels draw black: fill the shape with solid glass instead, and follow the compositor live.
    def solid(*_):
        ctx = win.get_style_context(); (ctx.remove_class if win.get_screen().is_composited() else ctx.add_class)("aq-solid"); win.queue_draw()
    solid(); win.get_screen().connect("composited-changed", solid)
    if (tier == "lightweight" and not clear) or not win.get_screen().is_composited(): return
    v = win.get_screen().get_rgba_visual()
    if v and not win.get_realized(): win.set_visual(v)
    if clear: win.get_style_context().add_class("aq-clear")
    if tier == "lightweight" or (tier != "full" and not clear): return   # no KWin blur for this window: no blur regions to send
    def blur(w, *_):
        if w.get_window() is None: return
        if radius: blur_rounded(w, w.get_allocated_width(), w.get_allocated_height(), radius)
        else: _set_blur(w, [])
    win.connect("realize", blur)
    if radius: win.connect("size-allocate", lambda w, a: blur_rounded(w, a.width, a.height, radius))
    if win.get_realized(): blur(win)
def _set_blur(w, rects):
    """Applies only the newest blur shape, once things settle, so an older update can't land last."""
    val = ",".join(str(int(n)) for r in rects for n in r) if rects else "0,0,32767,32767"
    w._aq_want = val
    if getattr(w, "_aq_timer", None): return
    def apply():
        w._aq_timer = None; gw = w.get_window(); val = w._aq_want
        if gw is None or getattr(w, "_aq_blur", None) == val: return False
        w._aq_blur = val
        try: subprocess.Popen(["xprop", "-id", str(gw.get_xid()), "-f", "_KDE_NET_WM_BLUR_BEHIND_REGION", "32c", "-set", "_KDE_NET_WM_BLUR_BEHIND_REGION", val], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)   # never block the UI on it
        except OSError: pass
        return False
    w._aq_timer = GLib.timeout_add(60, apply)
def round_rects(width, height, r, n=None):
    """A rounded rectangle as non-overlapping rectangles: bands that step in along each corner's curve (n bands per corner)."""
    r = min(r, width // 2, height // 2); n = n or max(1, min(6, r // 4)); top = []
    for i in range(n):
        y0 = r * i // n; y1 = r * (i + 1) // n
        if y1 <= y0: continue
        dy = r - y0; inset = int(r - (max(0, r * r - dy * dy)) ** .5 + .999)   # inset at the band's outer edge, so nothing shows past the curve
        top.append((y0, y1 - y0, inset))
    rects = [(ins, y, width - 2 * ins, h) for y, h, ins in top]
    if height - 2 * r > 0: rects.append((0, r, width, height - 2 * r))
    return rects + [(ins, height - y - h, width - 2 * ins, h) for y, h, ins in top]
def _shape_rounded(w, width, height, r):
    import cairo
    if width < 2 or height < 2 or getattr(w, "_aq_shape", None) == (width, height): return
    w._aq_shape = (width, height); reg = cairo.Region([cairo.RectangleInt(*x) for x in round_rects(width, height, r, n=max(1, min(r, height // 2)))])
    w.shape_combine_region(reg)
def blur_rounded(w, width, height, r):
    """Blur region for a rounded rectangle or capsule. Bands never overlap (KWin blurs overlapping or one-pixel rectangles unevenly)."""
    if width < 2 or height < 2: return
    _set_blur(w, round_rects(width, height, r))
def apply_kwin_blur(s=None):
    """Keeps KWin's blur strength in step with the glass slider."""
    g = (s or settings())["glass"]; strength = 4 + round(g / 100 * 10)
    for tool in ("kwriteconfig6", "kwriteconfig5"):
        try:
            subprocess.run([tool, "--file", "kwinrc", "--group", "Effect-blur", "--key", "BlurStrength", str(strength)], capture_output=True, timeout=5); break
        except (OSError, subprocess.TimeoutExpired): continue
    try: subprocess.Popen(["dbus-send", "--session", "--type=signal", "/KWin", "org.kde.KWin.reloadConfig"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError: pass
# ---- icons in the logo's colour
_icache = {}
def tinted_icon(gicon, size, color=None):
    """An app icon drawn in one colour (the logo's white by default) so the bar reads as a set.
    Symbolic variants are used when the theme has them; otherwise the full-colour icon is shown as it is."""
    s = settings(); color = color or s["icon_color"]
    if gicon and "quicksilver" in gicon.to_string(): color = "original"   # a silver blob turned flat white loses its shape; it keeps its own shading
    key = (gicon.to_string() if gicon else "", size, color)
    if key in _icache: return _icache[key]
    theme = Gtk.IconTheme.get_default(); pb = None
    if color != "original":
        names = gicon.get_names() if isinstance(gicon, Gio.ThemedIcon) else []
        for n in names:
            info = theme.lookup_icon(n + "-symbolic", size, Gtk.IconLookupFlags.FORCE_SIZE)
            if info and info.is_symbolic():   # GTK falls back to the full-colour icon when there's no symbolic one
                try:
                    r, g, b = rgb(color); pb, _ = info.load_symbolic(Gdk.RGBA(r / 255, g / 255, b / 255, 1), None, None, None); break
                except GLib.Error: pb = None
    if pb is None:
        info = theme.lookup_by_gicon(gicon or Gio.ThemedIcon.new("application-x-executable"), size, Gtk.IconLookupFlags.FORCE_SIZE)
        try: pb = info.load_icon() if info else None
        except GLib.Error: pb = None
        if pb is None:
            info = theme.lookup_icon("application-x-executable", size, Gtk.IconLookupFlags.FORCE_SIZE); pb = info.load_icon()
        # no one-colour version: flattening a full-colour logo (Chromium, Steam) leaves a white blob, so it keeps its own colours
    if pb.get_width() != size: pb = pb.scale_simple(size, size, GdkPixbuf.InterpType.BILINEAR)
    _icache[key] = pb; return pb
def recolor(pb, color):
    """Maps an icon's brightness onto one colour, keeping its shape and inner detail. "original" keeps the icon's own colours."""
    if not color or color == "original": return pb
    pb = pb if pb.get_has_alpha() else pb.add_alpha(False, 0, 0, 0)
    w, h, rs, n = pb.get_width(), pb.get_height(), pb.get_rowstride(), pb.get_n_channels(); px = bytearray(pb.get_pixels()); cr, cg, cb = rgb(color)
    for y in range(h):
        o = y * rs
        for x in range(w):
            i = o + x * n
            if px[i + 3] == 0: continue
            l = (px[i] * 299 + px[i + 1] * 587 + px[i + 2] * 114) / 255000; k = min(1, .66 + .34 * l * 1.6)
            px[i], px[i + 1], px[i + 2] = int(cr * k), int(cg * k), int(cb * k)
    return GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(px)), GdkPixbuf.Colorspace.RGB, True, 8, w, h, rs)
def clear_icon_cache(): _icache.clear()
# ---- dialogs: every question and message in Trident uses this one glass card
def dialog(parent, title, body="", buttons=(("Cancel", False), ("OK", True)), entry=None, icon=None, danger=False, selectable=False):
    """A rounded glass dialog, centred over its parent (or the screen). Returns the chosen button's value;
    with entry=(default, secret) it returns (value, text). Escape picks the first button, Enter the last."""
    w = Gtk.Window(type=Gtk.WindowType.TOPLEVEL); w.set_decorated(False); w.set_modal(True); w.set_keep_above(True); w.set_skip_taskbar_hint(True); w.set_type_hint(Gdk.WindowTypeHint.DIALOG); w.set_resizable(False)
    if parent: w.set_transient_for(parent); w.set_position(Gtk.WindowPosition.CENTER_ON_PARENT)
    else: w.set_position(Gtk.WindowPosition.CENTER)
    glass_window(w, radius=24); o = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10); o.get_style_context().add_class("aq-panel")
    for f in (o.set_margin_top, o.set_margin_bottom, o.set_margin_start, o.set_margin_end): f(0)
    inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10); inner.set_border_width(22); o.add(inner); w.add(o)
    if icon:
        im = Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.DIALOG); im.set_pixel_size(48); inner.pack_start(im, False, False, 0)
    t = Gtk.Label(); t.set_markup(f"<span size='large' weight='bold'>{GLib.markup_escape_text(title)}</span>"); t.set_line_wrap(True); t.set_max_width_chars(42); t.set_justify(Gtk.Justification.CENTER); inner.pack_start(t, False, False, 0)
    if body:
        b = Gtk.Label(label=body); b.set_selectable(selectable); b.set_line_wrap(True); b.set_max_width_chars(48); b.set_justify(Gtk.Justification.CENTER); b.get_style_context().add_class("dim-label"); inner.pack_start(b, False, False, 0)
    e = None
    if entry is not None:
        e = Gtk.Entry(); e.set_text(entry[0] or ""); e.set_visibility(not entry[1]); e.set_activates_default(True); inner.pack_start(e, False, False, 4)
    row = Gtk.Box(spacing=8, homogeneous=True); row.set_margin_top(8); inner.pack_start(row, False, False, 0)
    res = {"v": buttons[0][1] if buttons else None}; loop = GLib.MainLoop()
    def pick(v): res["v"] = v; w.destroy()
    for i, (label, value) in enumerate(buttons):
        bt = Gtk.Button(label=label); bt.connect("clicked", lambda _b, v=value: pick(v)); row.pack_start(bt, True, True, 0)
        if i == len(buttons) - 1:
            bt.get_style_context().add_class("destructive-action" if danger else "suggested-action"); bt.set_can_default(True); w.set_default(bt)
    w.connect("key-press-event", lambda _w, ev: (pick(buttons[0][1]), True)[1] if ev.keyval == Gdk.KEY_Escape and buttons else False)
    w.connect("destroy", lambda *_: loop.quit()); w.show_all()
    (e or row.get_children()[-1] if buttons else w).grab_focus(); loop.run()
    return (res["v"], e.get_text()) if e is not None else res["v"]

def chip(icon_name, color, size=26):
    """A macOS-style icon chip: a white symbol on a rounded square of colour with a soft top highlight."""
    import cairo
    from gi.repository import Gtk
    da = Gtk.DrawingArea(); da.set_size_request(size, size); da.set_valign(Gtk.Align.CENTER); da.set_halign(Gtk.Align.CENTER); r, g, b = (c / 255 for c in rgb(color))
    pb = None
    try:
        info = Gtk.IconTheme.get_default().lookup_icon(icon_name + "-symbolic", int(size * .62), Gtk.IconLookupFlags.FORCE_SYMBOLIC) or Gtk.IconTheme.get_default().lookup_icon(icon_name, int(size * .62), 0)
        if info: pb = info.load_symbolic(Gdk.RGBA(1, 1, 1, 1), None, None, None)[0] if info.is_symbolic() else info.load_icon()
    except GLib.Error: pass
    def draw(w, cr):
        k = size * .26; cr.new_sub_path()
        for x, y, a0 in ((size - k, k, -1.5708), (size - k, size - k, 0), (k, size - k, 1.5708), (k, k, 3.1416)): cr.arc(x, y, k, a0, a0 + 1.5708)
        cr.close_path(); grad = cairo.LinearGradient(0, 0, 0, size); grad.add_color_stop_rgb(0, min(1, r * 1.18 + .05), min(1, g * 1.18 + .05), min(1, b * 1.18 + .05)); grad.add_color_stop_rgb(1, r * .85, g * .85, b * .85)
        cr.set_source(grad); cr.fill_preserve(); cr.set_source_rgba(1, 1, 1, .22); cr.set_line_width(1); cr.stroke()
        if pb: Gdk.cairo_set_source_pixbuf(cr, pb, (size - pb.get_width()) / 2, (size - pb.get_height()) / 2); cr.paint()
        return False
    da.connect("draw", draw); return da
