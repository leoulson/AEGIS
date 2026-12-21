"""AEGIS home, navigation and keyboard shortcuts for the native GTK client."""
import time
from gi.repository import Gtk, GLib, Gdk, Pango
from . import __version__, panel, visual
from .native import Window

VERT = Gtk.Orientation.VERTICAL
MODES = ("Acervo", "Favoritos", "Flashcards", "Histórico")
OTHER = {"Tecnologia", "Governança", "Sobre o projeto"}


def pack(box, child, expand=False):
    box.pack_start(child, expand, True, 0)
    return child


def styled(widget, *classes):
    for name in classes:
        widget.get_style_context().add_class(name)
    return widget


def label(text, style=None, trim=False):
    widget = Gtk.Label(label=text, xalign=0)
    if trim:
        widget.set_ellipsize(Pango.EllipsizeMode.END)
    return styled(widget, style) if style else widget


def action(title, callback, content=None):
    widget = Gtk.Button()
    widget.get_accessible().set_name(title)
    if content is None:
        widget.set_label(title)
    else:
        widget.add(content)
    widget.connect("clicked", lambda *_: callback())
    return widget


def scroller(child):
    scroll = Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scroll.add(child)
    return scroll


class Dashboard(Window):
    is_modern = True

    def build(self):
        self.set_name("desk")
        self.mode = 0
        self.return_home = False
        self.theme = panel.load_settings()
        self.css = Gtk.CssProvider()
        self.large = False
        self.layout = None
        self.collapsed = False
        self.specialties = {}
        self.navigation = {}
        self.apply_style()
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(), self.css, 610)
        self.connect("destroy", self.cleanup)
        outer = Gtk.Box(orientation=VERT)
        self.add(outer)
        shell = pack(outer, Gtk.Box(), True)
        summary = panel.summary(self.database)
        self.side = pack(shell, self.sidebar(summary))
        self.side.show_all()
        self.side.set_no_show_all(True)
        self.content = pack(shell, Gtk.Box(orientation=VERT), True)
        self.toolbar()
        self.stack = pack(self.content, Gtk.Stack(homogeneous=False), True)
        self.landing = Gtk.Box(orientation=VERT)
        self.start_scroll = scroller(self.landing)
        self.stack.add_named(self.start_scroll, "home")
        catalog = Gtk.Box(orientation=VERT, spacing=8, margin=10)
        self.stack.add_named(catalog, "catalog")
        heading = pack(catalog, Gtk.Box(spacing=6))
        self.title = pack(heading, label("", "heading", True), True)
        pack(heading, styled(action("Início", self.show_home), "link"))
        self.empty = pack(catalog, label("", "hint", True))
        self.empty.set_no_show_all(True)
        self.build_pages(catalog)
        self.table.set_activate_on_single_click(True)
        self.table.get_column(0).set_fixed_width(165)
        self.actions.set_margin_top(6)
        self.actions.set_margin_bottom(6)
        bottom = pack(outer, Gtk.Box(name="bottom", spacing=12))
        self.status = pack(bottom, label("", trim=True), True)
        self.status.set_margin_start(12)
        self.status.set_margin_top(6)
        self.status.set_margin_bottom(6)
        self.link = pack(bottom, label(""))
        self.free = pack(bottom, label(""))
        self.clock = pack(bottom, styled(label(""), "heavy"))
        self.clock.set_margin_end(12)
        self.poll()
        self.timer = GLib.timeout_add_seconds(15, self.poll)
        self.build_home()
        self.connect("size-allocate", self.resize_layout)
        self.show_home(summary)

    def cleanup(self, *_):
        if hasattr(self, "timer"):
            GLib.source_remove(self.timer)
        Gtk.StyleContext.remove_provider_for_screen(self.get_screen(), self.css)

    def poll(self):
        network, space = panel.system_status(self.database)
        self.link.set_text(network)
        self.free.set_text(space)
        self.clock.set_text(time.strftime("%H:%M"))
        return True

    def sidebar(self, summary):
        side = Gtk.Box(orientation=VERT, name="sidebar")
        logo = pack(side, Gtk.Box(spacing=9, margin_start=16, margin_top=12, margin_bottom=12))
        pack(logo, visual.icon("shield", size=29))
        pack(logo, Gtk.Label(label="AEGIS", name="brand"))
        items = Gtk.Box(orientation=VERT, spacing=3, margin_start=8, margin_end=8, margin_bottom=10)
        pack(side, scroller(items), True)

        def add(key, text, symbol, call, count=None):
            line = Gtk.Box(spacing=9)
            if symbol:
                pack(line, visual.icon(symbol))
            pack(line, label(text, trim=True), True)
            if count is not None:
                pack(line, label(str(count), "counter"))
            widget = pack(items, action(text, call, line))
            widget.set_tooltip_text(text)
            self.navigation[key] = widget
            return widget

        add("home", "Início", "home", self.show_home)
        for i, symbol in enumerate(("books", "saved", "cards", "clock")):
            add(i, MODES[i], symbol, lambda m=i: self.show_catalog(m))
        pack(items, Gtk.Separator(name="divider", margin=6))
        heading = pack(items, label("ESPECIALIDADES", "sideheading"))
        heading.set_margin_start(10)
        heading.set_margin_bottom(6)
        for name, count in summary["categories"]:
            if name not in OTHER:
                self.specialties[name] = add(name, name, None, lambda c=name: self.show_catalog(0, c), count)
        return side

    def toolbar(self):
        self.tools = pack(self.content, Gtk.Box(name="tools", spacing=3))

        def tool(tip, callback, content):
            widget = pack(self.tools, action(tip, callback, content))
            widget.set_tooltip_text(tip)
            widget.set_margin_top(8)
            widget.set_margin_bottom(8)
            return widget

        self.icons = {}
        def symbol(name):
            self.icons[name] = Gtk.Image()
            return self.icons[name]

        self.small_logo = pack(self.tools, visual.icon("shield", size=22))
        self.small_logo.set_margin_start(10)
        self.small_logo.set_no_show_all(True)
        self.burger = tool("Menu de navegação · F9", self.toggle_side, symbol("menu"))
        self.burger.set_margin_start(5)
        self.query = Gtk.SearchEntry(placeholder_text="Buscar no acervo  ·  Ctrl+K", max_length=512,
                                     width_chars=8, valign=Gtk.Align.CENTER)
        self.query.connect("activate", lambda *_: self.search(True))
        self.query.connect("stop-search", lambda *_: self.show_home())
        pack(self.tools, self.query, True)
        self.find_button = tool("Buscar · Enter", lambda: self.search(True), label("Buscar"))
        self.smaller = tool("Diminuir texto de leitura · Ctrl+−", lambda: self.appearance(-2), label("A−"))
        self.bigger = tool("Aumentar texto de leitura · Ctrl++", lambda: self.appearance(2), label("A+"))
        self.theme_btn = tool("Alternar tema · Ctrl+T", self.appearance, symbol("theme"))
        tool("Atualizar aplicativo · Alt+U", self.update, symbol("update"))
        tool("Sair do AEGIS · F10", self.close, symbol("power")).set_margin_end(6)
        self.refresh_icons()

    def refresh_icons(self):
        dark = self.theme["theme"] == "dark"
        for name, image in self.icons.items():
            symbol = ("sun" if dark else "moon") if name == "theme" else name
            image.set_from_pixbuf(visual.pixbuf(symbol, "#d1e4e9" if dark else "#345664", 18))
            if image.get_pixbuf() is None:
                image.set_from_icon_name(visual.FALLBACK[symbol] + "-symbolic", Gtk.IconSize.BUTTON)
        self.smaller.set_sensitive(self.theme["font"] > 14)
        self.bigger.set_sensitive(self.theme["font"] < 22)

    def apply_style(self):
        self.css.load_from_data(visual.style(self.theme["theme"] == "dark", self.theme["font"], self.large))

    def appearance(self, delta=0):
        if delta:
            self.theme["font"] = min(22, max(14, self.theme["font"] + delta))
        else:
            self.theme["theme"] = "light" if self.theme["theme"] == "dark" else "dark"
        self.apply_style()
        self.refresh_icons()
        if not panel.save_settings(**self.theme):
            self.status.set_text("Aparência aplicada somente nesta sessão")

    def build_home(self):
        # GtkOverlay does not paint its CSS background in GTK 3. Use a box.
        self.banner = pack(self.landing, Gtk.Box(name="cover"))
        hero = pack(self.banner, Gtk.Overlay(), True)
        self.intro = Gtk.Box(orientation=VERT, spacing=4)
        hero.add(self.intro)
        pack(self.intro, label("Biblioteca médica", "title"))
        self.subtitle = pack(self.intro, label("", "subtitle", True))
        line = Gtk.Box(spacing=9)
        pack(line, styled(label("Explorar acervo"), "heavy"))
        pack(line, visual.icon("arrow", "#182d37", 16))
        self.explore = pack(self.intro, action("Explorar acervo", self.show_catalog, line))
        self.explore.set_halign(Gtk.Align.START)
        self.explore.set_margin_top(6)
        self.cover = Gtk.Image(halign=Gtk.Align.END, valign=Gtk.Align.CENTER)
        self.cover.set_margin_end(10)
        self.cover.set_no_show_all(True)
        hero.add_overlay(self.cover)
        hero.set_overlay_pass_through(self.cover, True)
        self.quick = pack(self.landing, Gtk.Box(spacing=10, homogeneous=True))
        self.metrics = []
        self.tiles = []
        for title, glyph, tone, shade, callback in (
            ("Favoritos", "saved", "a", "#b25420", lambda: self.show_catalog(1)),
            ("Flashcards", "cards", "b", "#146c64", lambda: self.show_catalog(2)),
            ("Calculadora", "calc", "c", "#385eab", self.calculate)):
            row = Gtk.Box(spacing=9)
            badge = pack(row, styled(Gtk.Box(valign=Gtk.Align.CENTER), "badge", tone))
            pack(badge, visual.icon(glyph, shade, 19), True)
            captions = pack(row, Gtk.Box(orientation=VERT, spacing=2), True)
            pack(captions, label(title, "heavy", True))
            self.metrics.append(pack(captions, label("", "hint", True)))
            self.tiles.append(pack(self.quick, styled(action(title, callback, row), "tile")))
        self.metrics[2].set_text("Doses  ·  F2")
        self.section = pack(self.landing, Gtk.Box())
        self.recent_heading = pack(self.section, label("", "heading", True), True)
        pack(self.section, styled(action("Histórico", lambda: self.show_catalog(3)), "link"))
        self.recent = pack(self.landing, Gtk.Box(orientation=VERT, spacing=4))

    def resize_layout(self, _window, area):
        large = area.width >= 1000 and area.height >= 620
        narrow = area.width < 745
        tiny = area.width < 540
        key = (large, narrow, tiny)
        if key == self.layout:
            return
        self.layout = key
        self.large = large
        self.side.set_size_request(228 if large else 193, -1)
        self.side.set_visible(not narrow and not self.collapsed)
        self.apply_style()
        self.landing.set_spacing(18 if large else 9)
        self.landing.set_margin_start(28 if large else 12)
        self.landing.set_margin_end(28 if large else 12)
        self.landing.set_margin_top(22 if large else 12)
        self.landing.set_margin_bottom(15)
        self.intro.set_margin_start(26 if large else 16)
        self.intro.set_margin_top(27 if large else 13)
        self.intro.set_margin_bottom(27 if large else 13)
        self.intro.set_spacing(8 if large else 4)
        self.cover.set_from_pixbuf(visual.pixbuf("cover", "", 160 if large else 110))
        self.fit_header()
        self.quick.set_orientation(VERT if tiny else Gtk.Orientation.HORIZONTAL)
        self.free.set_visible(not tiny)
        self.table.get_column(0).set_visible(not tiny)

    def fit_header(self):
        if self.layout:
            _, narrow, tiny = self.layout
            self.cover.set_visible(not tiny and not (narrow and self.side.get_visible()))
            self.small_logo.set_visible(not self.side.get_visible() and not tiny)

    def toggle_side(self):
        self.collapsed = self.side.get_visible()
        self.side.set_visible(not self.collapsed)
        self.fit_header()
        if not self.collapsed:
            self.navigation["home"].grab_focus()
        else:
            self.query.grab_focus()

    def highlight(self, selected):
        for key, widget in self.navigation.items():
            ctx = widget.get_style_context()
            (ctx.add_class if key == selected else ctx.remove_class)("active")
        if self.layout and self.layout[1]:
            self.side.hide()
            self.fit_header()

    def show_home(self, summary=None):
        self.query.set_text("")
        self.mode, self.category = 0, ""
        self.return_home = False
        self.stack.set_visible_child_name("home")
        self.highlight("home")
        super().search()
        data = summary if summary is not None else panel.summary(self.database)
        self.subtitle.set_text(f'{data["total"]} documentos   ·   {len(self.specialties)} especialidades')
        saved = data["favorites"]
        self.metrics[0].set_text("1 salvo" if saved == 1 else f"{saved} salvos")
        self.metrics[1].set_text(f'{data["cards"]} cartões')
        self.status.set_text("AEGIS " + __version__ + "    ·    Uso educacional")
        for child in self.recent.get_children():
            child.destroy()
        self.recent_heading.set_text("Leituras recentes" if data["recent"] else "Para começar")
        by_id = {item["id"]: i for i, item in enumerate(self.rows)}
        entries = data["recent"] or [item for item in self.rows if item["category"] not in OTHER][:3]
        for item in entries:
            if item["id"] not in by_id:
                continue
            row = Gtk.Box(spacing=10)
            pack(row, visual.icon("read", "#45998d"))
            pack(row, label(item["title"], trim=True), True)
            pack(row, label(item["category"], "hint", True))
            pack(row, visual.icon("next", "#7595a2", 14))
            index = by_id[item["id"]]
            entry = action(item["title"], lambda i=index: self.open_row(i), row)
            entry.set_tooltip_text(item["title"])
            pack(self.recent, styled(entry, "row"))
        self.recent.show_all()
        self.start_scroll.get_vadjustment().set_value(0)
        self.explore.grab_focus()

    def show_catalog(self, mode=0, category=""):
        self.query.set_text("")
        self.mode, self.category = mode, category
        self.search(True)

    def current_mode(self):
        return self.mode

    def search(self, focus=False):
        self.return_home = False
        self.stack.set_visible_child_name("catalog")
        self.highlight(self.category or self.mode)
        super().search(focus)
        self.title.set_text(f"{self.category or MODES[self.mode]}  ·  {len(self.rows)}")
        self.empty.set_visible(not self.rows)
        if not self.rows:
            self.empty.set_text("Nenhum resultado. Altere a busca ou selecione Acervo.")
            self.query.grab_focus()

    def result_status(self):
        return "Enter abre   ·   Esc volta   ·   F2 cálculo   ·   F10 sair"

    def open_row(self, index):
        self.return_home = self.stack.get_visible_child_name() == "home"
        super().open_row(index)

    def home(self):
        if self.return_home:
            self.show_home()
        else:
            super().home()

    def keys(self, window, event):
        if self.confirm_button is not None:
            return super().keys(window, event)
        key = Gdk.keyval_name(event.keyval)
        ctrl = event.state & Gdk.ModifierType.CONTROL_MASK
        if key == "Escape" and self.stack.get_visible_child_name() != "reader":
            self.show_home()
        elif key == "F9":
            self.toggle_side()
        elif ctrl and key in ("k", "K"):
            if self.category or self.mode:
                self.mode, self.category = 0, ""
                self.search()
            self.query.grab_focus()
            self.query.select_region(0, -1)
        elif ctrl and key in ("t", "T"):
            self.appearance()
        elif ctrl and key in ("minus", "KP_Subtract", "plus", "equal", "KP_Add"):
            self.appearance(-2 if key in ("minus", "KP_Subtract") else 2)
        elif event.state & Gdk.ModifierType.MOD1_MASK and key in ("u", "U"):
            self.update()
        elif event.state & Gdk.ModifierType.MOD1_MASK and key in ("a", "A"):
            self.show_catalog()
        else:
            return super().keys(window, event)
        return True
