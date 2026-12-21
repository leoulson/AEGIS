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
    "search": "M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0 M15 15l6 6",
    "menu": "M3 5h18 M3 12h18 M3 19h18",
    "power": "M12 2v10 M6 5a9 9 0 1 0 12 0",
    "update": "M21 4v6h-6 M21 10a9 9 0 0 0-16-4 M3 20v-6h6 M3 14a9 9 0 0 0 16 4",
    "moon": "M21 14A10 10 0 0 1 10 3a9.4 9.4 0 1 0 11 11z",
    "sun": "M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0 M12 1v2 M12 21v2 M1 12h2 M21 12h2 M4 4l2 2 M18 18l2 2 M4 20l2-2 M18 6l2-2",
    "arrow": "M4 12h15 M14 6l6 6-6 6",
    "next": "M9 5l7 7-7 7",
    "read": "M12 6Q6 2 2 4v15q5-2 10 2 5-4 10-2V4q-5-2-10 2v15",
}
FALLBACK = {"menu": "open-menu", "power": "system-shutdown", "update": "view-refresh",
            "search": "edit-find", "moon": "weather-clear-night", "sun": "weather-clear",
            "home": "go-home", "books": "folder", "saved": "starred", "next": "go-next"}

SHIELD = ('<path fill="#ff8b50" d="M12 1 22 5v6c0 6-5 10-10 12C7 21 2 17 2 11V5Z"/>'
          '<path fill="#142b37" d="M10.3 6h3.4v3.6h3.6V13h-3.6v3.6h-3.4V13H6.7V9.6h3.6Z"/>')

# Static illustration is rendered once at the chosen size, not on every redraw.
BOOK = """
<circle cx="161" cy="83" r="80" fill="#20605f"/>
<circle cx="161" cy="83" r="92" fill="none" stroke="#38807a" stroke-dasharray="2,5"/>
<path d="M2 67h34l6-7 7 18 8-36 9 25h32m120 0h20l6-9 6 17 7-26 6 18h31"
      stroke="#65c1ab" stroke-width="1.6" fill="none"/>
<g transform="translate(85 26)" stroke-linecap="round" stroke-linejoin="round">
 <path fill="#0e383f" d="M3 30l59-8 14 9 15-9 61 8v77H94l-18 7-18-7H3z"/>
 <path fill="#76c6b3" d="M4 24l68 13h8l68-13v75c-28-4-50-5-72 6C54 94 32 95 4 99z"/>
 <path fill="#bbe8d7" d="M11 18q32-7 65 13 33-20 65-13v74q-36-6-65 10-29-16-65-10z"/>
 <path fill="#fff9e9" d="M17 10q31-3 59 16v72Q48 80 17 84z"/>
 <path fill="#def3e8" d="M135 10q-31-3-59 16v72q28-18 59-14z"/>
 <path stroke="#8cb7ad" stroke-width="2.2" fill="none"
   d="M29 30q16 0 35 9M29 39q16 0 35 9M29 48q16 0 35 9M29 57q16 0 27 5M88 64q16-8 34-9M88 73q13-7 23-8"/>
 <path fill="#f67843" d="M101 25l9-2v10l10-2v9l-10 2v10l-9 2V44l-10 2v-9l10-2z"/>
 <path fill="#ff9156" d="M35 69l12 2v32l-6-6-6 4z"/>
</g>
<path fill="#ffb680" d="M215 8l2 7 7 2-7 2-2 7-2-7-7-2 7-2z"/>
<circle cx="86" cy="37" r="3" fill="#a5e3cf"/>
<circle cx="247" cy="108" r="3.5" fill="#ff965d"/>
"""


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


def style(dark, font, large):
    paper, card, line, ink, sub, accent, hover = (
        ("#101d27", "#1b303e", "#324956", "#f0f6f8", "#b1c7ce", "#7ee1c8", "#274452")
        if dark else
        ("#f2f6f7", "#ffffff", "#d9e3e7", "#183444", "#526c77", "#106d65", "#e7f4f1"))
    pad, size = (12, 15) if large else (8, 13)
    return f"""
#desk, #desk label, #desk button, #desk entry {{font-family: Sans; font-size:{size}px;}}
#desk, #desk viewport, #desk scrolledwindow {{background:{paper};color:{ink};}}
#desk button, #desk entry {{
  border:1px solid {line};color:{ink};background:{card};box-shadow:none;text-shadow:none;
  border-radius:7px;min-height:{pad+16}px;padding:4px {pad}px;min-width:0;
}}
#desk button:hover, #desk button:active {{background:{hover};color:{accent};}}
#desk button:disabled {{opacity:0.6;}}
#desk button:focus, #desk entry:focus, #desk treeview:focus {{
  box-shadow:inset 0 0 0 2px #f68a48;outline-style:none;
}}
#desk #sidebar, #desk #sidebar viewport, #desk #sidebar scrolledwindow {{
  background:#142b37;color:#f0f6f8;
}}
#desk #sidebar button {{
  background:transparent;border:0;color:#d7e5eb;padding:5px 10px;min-height:{pad+16}px;
}}
#desk #sidebar button:hover {{background:#213e4e;}}
#desk #sidebar button.active {{background:#24514f;color:#97efda;}}
#desk #sidebar #brand {{color:white;letter-spacing:3px;font-size:19px;font-weight:800;}}
#desk #sidebar .sideheading {{color:#99b5c2;font-size:10px;letter-spacing:1px;font-weight:bold;}}
#desk #sidebar .counter {{font-size:11px;color:#abc3d0;}}
#desk #sidebar #divider {{background:#304957;min-height:1px;}}
#desk #tools, #desk #bottom {{background:{card};color:{sub};}}
#desk #tools {{border-bottom:1px solid {line};}}
#desk #bottom {{border-top:1px solid {line};}}
#desk #bottom label {{font-size:{size-1}px;}}
#desk #tools button {{border-color:transparent;color:{sub};font-weight:bold;padding:4px {pad}px;}}
#desk #tools entry {{background:{paper};color:{ink};caret-color:{ink};}}
#desk #tools entry placeholder {{color:{sub};}}
#desk #cover {{border-radius:12px;background:#114747;color:white;}}
#desk #cover .title {{font-size:{30 if large else 23}px;font-weight:800;letter-spacing:-0.5px;}}
#desk #cover .subtitle {{color:#c1e5de;font-size:{size}px;}}
#desk #cover button {{background:#ff985e;color:#182d37;font-weight:bold;border:0;padding:4px 14px;}}
#desk #cover button:hover {{background:#ffb080;}}
#desk #cover button:focus {{box-shadow:inset 0 0 0 2px #fff9ed;}}
#desk .heading {{font-size:{size+3}px;font-weight:bold;color:{ink};}}
#desk .hint {{color:{sub};font-size:{size-1}px;}}
#desk .heavy {{font-weight:bold;}}
#desk .tile {{padding:{pad+2}px {pad+3}px;border-radius:10px;}}
#desk .badge {{border-radius:9px;min-width:{pad+24}px;min-height:{pad+24}px;}}
#desk .a {{background:#ffeddd;}}
#desk .b {{background:#d8f2ed;}}
#desk .c {{background:#e3ebfe;}}
#desk .row {{padding:{pad-2}px {pad+4}px;}}
#desk .link {{background:transparent;color:{accent};border:0;padding:2px 6px;font-weight:bold;}}
#desk treeview, #desk textview, #desk textview text {{
  background:{card};color:{ink};caret-color:{accent};
}}
#desk treeview {{-GtkTreeView-vertical-separator:16;font-size:{min(font,18)}px;}}
#desk treeview:selected, #desk textview text selection, #desk entry selection {{
  background:#146c64;color:white;
}}
#desk textview text {{font-size:{font}px;}}
#desk #confirm {{background:#ffac76;color:#142b37;font-weight:bold;min-height:30px;}}
""".encode()
