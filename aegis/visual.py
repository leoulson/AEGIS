"""Small embedded line drawings and styles for the GTK 3 shell. No web view."""
from functools import lru_cache
from gi.repository import GdkPixbuf, Gtk, GLib

FALLBACK = {"menu": "open-menu", "power": "system-shutdown", "settings": "preferences-system",
            "search": "edit-find", "moon": "weather-clear-night", "sun": "weather-clear",
            "home": "go-home", "books": "folder", "saved": "starred", "next": "go-next"}

@lru_cache(maxsize=32)
def pixbuf(name, color, size):
    from base64 import b64decode
    from .artwork import PNG
    data = PNG.get((name, color, size))
    if not data:
        return None
    try:
        loader = GdkPixbuf.PixbufLoader.new_with_type("png")
        loader.write(b64decode(data))
        loader.close()
        return loader.get_pixbuf()
    except GLib.Error:
        return None


@lru_cache(maxsize=6)
def brand_pixbuf(width, light=False):
    """Same offline artwork in the installed and extracted layouts."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    app = root / "app"
    if not app.is_dir():
        app = root / "aegis-linux" / "app"
    path = app / ("brand-light.png" if light else "brand.png")
    try:
        return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), width, -1, True)
    except GLib.Error:
        return None


def brand(width, light=False):
    pix = brand_pixbuf(width, light)
    if pix is None:
        return Gtk.Label(label="AEGIS", name="brand")
    mark = Gtk.Image.new_from_pixbuf(pix)
    mark.get_accessible().set_name("AEGIS")
    return mark


def icon(name, color="#bcd1d9", size=18):
    data = pixbuf(name, color, size)
    if data:
        return Gtk.Image.new_from_pixbuf(data)
    if name == "cover":
        return Gtk.Image()
    fallback = FALLBACK.get(name, "text-x-generic")
    return Gtk.Image.new_from_icon_name(fallback + "-symbolic", Gtk.IconSize.BUTTON)


def style(dark, font, large, scale=100, contrast=False):
    paper, card, line, ink, sub, accent, hover = (
        ("#172120", "#202e2c", "#384745", "#f2f1eb", "#b7c5c0", "#9fd6bf", "#283d37")
        if dark else
        ("#faf9f6", "#ffffff", "#dedfd8", "#21332f", "#576964", "#185c4e", "#edf1eb"))
    if contrast:
        ink = sub = accent = "#ffffff" if dark else "#000000"
        paper = card = "#000000" if dark else "#ffffff"
        line = ink
    side = "#101b19" if contrast else "#1a3532"
    pad = 11 if large else 7
    size = round((15 if large else 13) * scale / 100)
    return f"""
#desk, #desk label, #desk button, #desk entry {{font-family: Sans;font-size:{size}px;}}
#desk, #desk viewport, #desk scrolledwindow {{background:{paper};color:{ink};}}
#desk button, #desk entry {{
  border:1px solid {line};color:{ink};background:{card};box-shadow:none;text-shadow:none;
  border-radius:5px;min-height:{pad+17}px;padding:4px {pad}px;min-width:0;
}}
#desk button:hover, #desk button:active {{background:{hover};color:{accent};}}
#desk button:disabled {{opacity:0.6;}}
#desk button:focus, #desk entry:focus, #desk treeview:focus {{
  box-shadow:inset 0 0 0 2px #ce7c3e;outline-style:none;
}}
#desk #sidebar, #desk #sidebar viewport, #desk #sidebar scrolledwindow {{
  background:{side};color:#f0f6f2;
}}
#desk #sidebar button {{background:transparent;border:0;color:#e5edea;padding:5px 10px;min-height:{pad+16}px;}}
#desk #sidebar button:hover {{background:#284742;}}
#desk #sidebar button.active {{background:#365953;color:white;font-weight:bold;}}
#desk #sidebar #brand {{color:#fffaf1;letter-spacing:2px;font-size:19px;font-weight:700;}}
#desk #sidebar .sideheading {{color:#f1c194;font-size:{size-1}px;font-weight:bold;}}
#desk #sidebar .counter {{font-size:{size-2}px;color:#c5d6d0;}}
#desk #sidebar #divider {{background:#405a55;min-height:1px;}}
#desk #sidebar #preferences {{border-top:1px solid #415b56;border-radius:0;padding:10px 18px;}}
#desk #tools, #desk #bottom {{background:{paper};color:{sub};}}
#desk #tools {{border-bottom:1px solid {line};}}
#desk #bottom {{border-top:1px solid {line};}}
#desk #bottom label {{font-size:{size-1}px;}}
#desk #tools button {{border-color:transparent;background:transparent;color:{sub};padding:4px {pad}px;}}
#desk #tools button:hover {{background:{hover};color:{accent};}}
#desk #tools entry {{background:{card};color:{ink};caret-color:{ink};}}
#desk #tools entry placeholder {{color:{sub};}}
#desk #cover {{border-bottom:1px solid {line};background:{paper};}}
#desk #cover .title, #desk .page-title {{
  font-family:"DejaVu Serif",serif;color:{ink};font-size:{35 if large else 25}px;letter-spacing:-1px;
}}
#desk .page-title {{font-size:{size+8}px;}}
#desk #cover .subtitle {{color:{sub};font-size:{size}px;}}
#desk button.primary {{background:#1c594c;color:#fffefa;font-weight:bold;border:0;padding:5px 16px;}}
#desk button.primary:hover {{background:#2c6e5d;}}
#desk button.primary:focus {{box-shadow:inset 0 0 0 2px #d89862;}}
#desk .heading {{font-size:{size+3}px;font-weight:bold;color:{ink};}}
#desk .hint {{color:{sub};font-size:{size-1}px;}}
#desk .heavy {{font-weight:bold;}}
#desk #recent button.row {{padding:{pad+3}px 3px;border:0;border-bottom:1px solid {line};border-radius:0;background:transparent;}}
#desk #recent button.row:hover {{background:{hover};}}
#desk button.link {{background:transparent;color:{accent};border:0;padding:4px 2px;}}
#desk button.link:hover {{text-decoration:underline;}}
#desk #quick {{border-bottom:1px solid {line};padding:3px 0;}}
#desk #quick button {{padding:4px 3px;}}
#desk #quick button:hover {{background:{hover};text-decoration:none;}}
#desk #quick .hint {{font-size:{size-2}px;}}
#desk .group-title {{font-weight:bold;color:{accent};}}
#desk .setting-row {{padding:7px 4px;border-bottom:1px solid {line};}}
#desk .setting-row label {{color:{ink};}}
#desk .setting-row button label {{color:inherit;}}
#desk .setting-row .hint {{color:{sub};}}
#desk .notice {{padding:8px 16px;background:{hover};color:{ink};}}
#desk .sample {{padding:10px;background:{card};color:{ink};}}
#desk checkbutton {{color:{ink};}}
#desk treeview, #desk textview, #desk textview text {{background:{card};color:{ink};caret-color:{accent};}}
#desk treeview {{-GtkTreeView-vertical-separator:16;font-size:{min(font,18)}px;}}
#desk treeview:selected, #desk textview text selection, #desk entry selection {{background:#146155;color:white;}}
#desk textview text {{font-size:{font}px;}}
#desk #confirm {{background:#ffbd84;color:#142b37;font-weight:bold;min-height:30px;}}
""".encode()
