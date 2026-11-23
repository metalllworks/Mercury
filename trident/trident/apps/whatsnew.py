#!/usr/bin/env python3
"""What's new: shown once after an update or a fresh install. Picture cards, one per new thing; a card opens what it describes."""
from trident.apps.base import *
NEW = [("Moving in?", "Bring your stuff over", "Files from Windows, macOS or Linux.", "document-import", "#0a84ff", "trident-import"),
       ("Stay safe", "Mercury Defender", "Firewall, virus scan and RSA keys.", "security-high", "#30d158", "trident-security"),
       ("For school and work", "Cinnabar Classroom", "Classes, grades, forums, calendar.", "applications-science", "#e2361f", ["quicksilver", "quicksilver://cinnabar/classroom.html"]),
       ("Learn", "Cinnabar Classroom", "Assign games and quizzes that grade themselves, and send grades to Skyward.", "applications-games", "#e2361f", ["quicksilver", "quicksilver://cinnabar/classroom.html"]),
       ("Ask anything", "Mercury Assistant", "A glass pill, top right. Mercury+A.", "system-search", "#bf5af2", "trident-assistant"),
       ("Snip it", "Screenshots", "Drag a box with Mercury+S.", "camera-photo", "#5e5ce6", None)]
def main():
    w = window("What's new", 980, 640); card_css(); v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin=26); w.add(scrolled(v, h=False))
    v.pack_start(cls(Gtk.Label(label="What's new in Mercury 1.1", xalign=0), "st-title"), False, False, 0); v.pack_start(cls(Gtk.Label(label="Public Beta 1.1. Click a card to try it. Every shortcut is under Help > Keyboard shortcuts.", xalign=0), "st-sub"), False, False, 0)
    g = Gtk.Grid(column_spacing=14, row_spacing=14, column_homogeneous=True); v.pack_start(g, False, False, 0)
    for i, (kicker, title, sub, icon, col, cmd) in enumerate(NEW): g.attach(hero(kicker, title, sub, icon, col, (lambda c=cmd: c and launch(c)), 180, tip=title, w=260), i % 3, i // 3, 1, 1)
    b = cls(Gtk.Button(label="Got it"), "st-get"); b.set_halign(Gtk.Align.END); b.connect("clicked", lambda *_: Gtk.main_quit()); v.pack_start(b, False, False, 6); w.show_all(); Gtk.main()
if __name__ == "__main__": main()
