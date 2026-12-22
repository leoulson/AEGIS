"""Small embedded line drawings and styles for the GTK 3 shell. No web view."""
from functools import lru_cache
from gi.repository import GdkPixbuf, Gtk, GLib

PATHS = {
    "home": "M3 10 12 3l9 7v11h-6v-7H9v7H3z",
    "books": "M3 4h4v16H3z M10 4v16 M14 5l4-1 4 15-4 1z M3 8h4 M3 16h4",
    "saved": "M5 4q0-1 1-1h12q1 0 1 1v17l-7-5-7 5z",
    "cards": "M3 9h15v12H3z M6 6h15v12 M9 3h11 M7 13h7 M7 17h4",
    "clock": "M3 11a9 9 0 1 1 2 7 M3 5v6h5 M12 7v6l4 2",
    "calc": "M5 2h14v20H5z M8 6h8v3H8z M9 13h.4 M15 13h.4 M9 17h.4 M15 17h.4",
    "menu": "M3 5h18 M3 12h18 M3 19h18",
    "power": "M12 2v10 M6 5a9 9 0 1 0 12 0",
    "settings": ("M10 2h4l.7 2.5 2 .9L19 4.2 21.8 8l-2 1.8.2 2.5 2 1.8-2 4-2.6-.6-2.1 1.3L14 22h-4"
                 "l-.9-2.9L7 17.6l-2.5.6-2.3-4 2-2-.1-2.4L2.2 8 5 4.2l2.5 1.3 1.8-1z M15.5 12a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0"),
    "moon": "M21 14A10 10 0 0 1 10 3a9.4 9.4 0 1 0 11 11z",
    "sun": "M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0 M12 1v2 M12 21v2 M1 12h2 M21 12h2 M4 4l2 2 M18 18l2 2 M4 20l2-2 M18 6l2-2",
    "arrow": "M4 12h15 M14 6l6 6-6 6",
    "next": "M9 5l7 7-7 7",
    "read": "M12 6Q6 2 2 4v15q5-2 10 2 5-4 10-2V4q-5-2-10 2v15",
}
FALLBACK = {"menu": "open-menu", "power": "system-shutdown", "settings": "preferences-system",
            "search": "edit-find", "moon": "weather-clear-night", "sun": "weather-clear",
            "home": "go-home", "books": "folder", "saved": "starred", "next": "go-next"}

SHIELD = ('<path fill="#eaa56c" d="M12 1 22 5v6c0 6-5 10-10 12C7 21 2 17 2 11V5Z"/>'
          '<path fill="#173833" d="M10.3 6h3.4v3.6h3.6V13h-3.6v3.6h-3.4V13H6.7V9.6h3.6Z"/>')

# An ink drawing of three bound volumes, shared by both themes.
BOOK = """
<g stroke="#356058" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.6">
<path fill="#729289" d="M33 97 170 73l92 21v16l-137 31-92-24Q25 107 33 97Z"/>
<path fill="#f7ead3" d="M126 125 260 96q-6 8 0 13l-134 29Z"/>
<path fill="none" stroke="#99977b" stroke-width="1" d="M131 129l113-25m-82 22 92-20m-121 29 45-10"/>
<path fill="#31564e" d="M33 97 125 123l137-29-89-21Z"/>
<path fill="#427568" d="M34 98q-10 7 0 19l92 24q-8-9 0-18Z"/>
<path fill="none" stroke="#e8c284" d="M42 103q-5 6 0 13m5-12q-5 7 0 13m60 4q-5 6 0 12m5-11q-5 6 0 12M57 113l40 11"/>
<path fill="#c58455" d="M46 73 180 48l76 22q9 9 0 22l-136 27-74-23Z"/>
<path fill="#f8eed6" d="M48 76q6 9 0 17l73 23 5-16Z"/>
<path fill="none" stroke="#b69b77" stroke-width="1" d="M53 81l64 20M54 86l64 20M54 90l50 16m-20-3 32 10"/>
<path fill="#dd9b67" d="M46 73 120 97l137-27-76-22Z"/>
<path fill="#a85a34" d="M120 97q-6 10 0 22l136-27q10-10 0-22Z"/>
<path stroke="#f9d6a6" fill="none" d="M133 98q-4 9 0 15m5-16q-4 9 0 15m101-35q5 7 1 15m4-16q5 7 1 15m-84 6 55-12m-43 14 32-7"/>
<path fill="#638579" d="M52 51 181 27l64 18v23L116 94 52 73Q42 62 52 51Z"/>
<path fill="#fff5db" d="M119 74l125-27q-6 9 0 18L118 91Z"/>
<path stroke="#839b8d" stroke-width="1" fill="none" d="M125 77l108-23m-109 28 82-18m-55 16 83-18m-30 2 34-7"/>
<path fill="#346456" d="M52 51 116 72l129-27-67-19Z"/>
<path fill="none" stroke="#d3c595" d="M65 51l112-22 56 16-116 23Z"/>
<path fill="#f1ddb5" stroke="none" d="M132 45l11-2 10 3 13-3 10 4-13 3 10 3-11 2-10-3-13 3-10-4 13-3Z"/>
<path fill="#274c44" d="M52 51q-10 12 0 22l65 21q-6-11 0-22Z"/>
<path fill="none" stroke="#ebca8a" d="M60 57q-5 8 0 16m4-15q-5 8 0 16m37-5q-5 8 0 17m4-16q-5 8 0 17M71 70l21 7"/>
<path fill="#dc703d" stroke="#944021" stroke-width="1" d="M191 66q4 4 5 19l6-6 8 3q0-14-5-19Z"/>
</g>"""


@lru_cache(maxsize=64)
def pixbuf(name, color, size):
    if name == "cover":
        body, view, width = BOOK, "0 0 300 150", 2 * size
    else:
        view, width = "0 0 24 24", size
        body = SHIELD if name == "shield" else (
            f'<path d="{PATHS[name]}" stroke="{color}" stroke-width="1.8" '
            'stroke-linejoin="round" stroke-linecap="round" fill="none"/>')
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{size}" viewBox="{view}">{body}</svg>'
    try:
        loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
        loader.write(svg.encode())
        loader.close()
        return loader.get_pixbuf()
    except GLib.Error:
        return None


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
#desk .group-title {{font-weight:bold;color:{accent};}}
#desk .setting-row {{padding:7px 4px;border-bottom:1px solid {line};}}
#desk .setting-row label {{color:{ink};}}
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
