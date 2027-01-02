"""AEGIS home, navigation and keyboard shortcuts for the native GTK client."""
import os
import time
import sqlite3
from gi.repository import Gtk, GLib, Gdk, Pango
from . import __version__, panel, visual, reading_tools, study
from .native import Window

VERT = Gtk.Orientation.VERTICAL
MODES = ("Acervo", "Favoritos", "Flashcards", "Histórico", "Revisar depois", "Sugestões")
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
        self.lean = os.getenv("AEGIS_LEAN") == "1"
        if self.lean:
            self.get_settings().set_property("gtk-enable-animations", False)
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
        self.areas = pack(outer, Gtk.Stack(homogeneous=False), True)
        shell = Gtk.Box()
        self.areas.add_named(shell, "library")
        self.center = None
        self.connect("delete-event", self.guard_exit)
        summary = panel.summary(self.database, home=True)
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
        self.folder_button = pack(heading, action("Pastas", self.choose_folder))
        self.folder_button.set_no_show_all(True)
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
        self.timer = GLib.timeout_add_seconds(60 if self.lean else 15, self.poll)
        self.build_home()
        self.connect("size-allocate", self.resize_layout)
        self.show_home(summary)

    def guard_exit(self, *_):
        return bool(self.center and self.center.busy)

    def open_settings(self, section="appearance"):
        if self.confirm_button is not None:
            return
        if self.center is None:
            from .settings import Settings
            self.center = Settings(self)
            self.areas.add_named(self.center, "settings")
            self.center.show_all()
        if self.areas.get_visible_child_name() == "library":
            self.last_focus = self.get_focus()
            self.last_status = self.status.get_text()
        self.areas.set_visible_child_name("settings")
        self.status.set_text("Configurações     ·     Esc para voltar")
        self.center.open(section)

    def close_settings(self):
        if not self.center or self.center.busy:
            return
        self.areas.set_visible_child_name("library")
        self.status.set_text(self.last_status)
        self.poll()
        if self.last_focus and self.last_focus.get_mapped():
            self.last_focus.grab_focus()
        else:
            self.query.grab_focus()

    def cleanup(self, *_):
        if hasattr(self, "timer"):
            GLib.source_remove(self.timer)
        Gtk.StyleContext.remove_provider_for_screen(self.get_screen(), self.css)

    def poll(self):
        network, space = panel.system_status(self.database)
        for widget, value in ((self.link, network), (self.free, space), (self.clock, time.strftime("%H:%M"))):
            if widget.get_text() != value:
                widget.set_text(value)
        return True

    def sidebar(self, summary):
        side = Gtk.Box(orientation=VERT, name="sidebar")
        self.logo = pack(side, visual.brand(132))
        self.logo.set_halign(Gtk.Align.START)
        self.logo.set_margin_start(17)
        self.logo.set_margin_top(10)
        self.logo.set_margin_bottom(10)
        items = Gtk.Box(orientation=VERT, spacing=3, margin_start=8, margin_end=8, margin_bottom=10)
        pack(side, scroller(items), True)

        def add(key, text, symbol, call, count=None):
            if self.lean:
                line = label(text, trim=True)
            else:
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
        add(4, MODES[4], "clock", lambda: self.show_catalog(4))
        add("exams", "Simulados", "cards", lambda: self.open_workbench("exams")).set_tooltip_text("Simulados · F6")
        add("learning", "Desempenho", "clock", lambda: self.open_workbench("learning")).set_tooltip_text(
            "Desempenho e avisos · F8")
        add("calc", "Calculadora", "calc", self.calculate)
        add("clinical", "Cálculos clínicos", "calc", lambda: self.open_workbench("clinical")).set_tooltip_text(
            "Ferramentas clínicas · F7")
        pack(items, Gtk.Separator(name="divider", margin=6))
        heading = pack(items, label("Especialidades", "sideheading"))
        heading.set_margin_start(10)
        heading.set_margin_bottom(6)
        for name, count in summary["categories"]:
            if name not in OTHER:
                self.specialties[name] = add(name, name, None, lambda c=name: self.show_catalog(0, c), count)
        footer = Gtk.Box(spacing=10)
        if not self.lean:
            pack(footer, visual.icon("settings", "#dae8e1"))
        pack(footer, label("Configurações"))
        self.preferences = pack(side, action("Configurações", self.open_settings, footer))
        self.preferences.set_name("preferences")
        self.preferences.set_tooltip_text("Configurações · Alt+S")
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

        self.small_logo = pack(self.tools, visual.brand(88))
        self.small_logo.set_margin_start(10)
        self.small_logo.set_no_show_all(True)
        self.burger = tool("Menu de navegação · F9", self.toggle_side, symbol("menu"))
        self.burger.set_margin_start(5)
        self.query = Gtk.SearchEntry(placeholder_text="Buscar no acervo  ·  Ctrl+K", max_length=512,
                                     width_chars=8, valign=Gtk.Align.CENTER)
        self.query.connect("activate", lambda *_: self.search(True))
        self.hints = Gtk.ListStore(str)
        completion = Gtk.EntryCompletion()
        completion.set_model(self.hints)
        completion.set_text_column(0)
        completion.set_minimum_key_length(2)
        completion.set_match_func(lambda *_: True)
        self.query.set_completion(completion)
        self.query.connect("search-changed", self.suggest_titles)
        self.query.connect("stop-search", lambda *_: self.show_home())
        pack(self.tools, self.query, True)
        self.find_button = tool("Buscar · Enter", lambda: self.search(True), label("Buscar"))
        self.smaller = tool("Diminuir texto de leitura · Ctrl+−", lambda: self.appearance(-2), label("A−"))
        self.bigger = tool("Aumentar texto de leitura · Ctrl++", lambda: self.appearance(2), label("A+"))
        self.theme_btn = tool("Alternar tema · Ctrl+T", self.appearance, symbol("theme"))
        self.gear = tool("Configurações · Alt+S", self.open_settings, symbol("settings"))
        self.gear.set_no_show_all(True)
        tool("Energia e saída · F10 para sair", lambda: self.open_settings("power"), symbol("power")).set_margin_end(6)
        self.refresh_icons()

    def refresh_icons(self):
        dark = self.theme["theme"] == "dark"
        if isinstance(self.small_logo, Gtk.Image):
            self.small_logo.set_from_pixbuf(visual.brand_pixbuf(88, not dark))
        for name, image in self.icons.items():
            symbol = ("sun" if dark else "moon") if name == "theme" else name
            pix = None if self.lean else visual.pixbuf(symbol, "#d1e4e9" if dark else "#345664", 18)
            if pix is None:
                image.set_from_icon_name(visual.FALLBACK[symbol] + "-symbolic", Gtk.IconSize.BUTTON)
            else:
                image.set_from_pixbuf(pix)
        self.smaller.set_sensitive(self.theme["font"] > 14)
        self.bigger.set_sensitive(self.theme["font"] < 22)

    def apply_style(self):
        self.css.load_from_data(visual.style(self.theme["theme"] == "dark", self.theme["font"], self.large,
                                              self.theme.get("scale", 100), self.theme.get("contrast", False)))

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
        self.banner = pack(self.landing, Gtk.Box(spacing=10, name="cover"))
        self.intro = pack(self.banner, Gtk.Box(orientation=VERT, spacing=6, valign=Gtk.Align.CENTER), True)
        pack(self.intro, label("Biblioteca médica", "title", True))
        self.subtitle = pack(self.intro, label("", "subtitle", True))
        self.explore = pack(self.intro, styled(action("Abrir acervo", self.show_catalog), "primary"))
        self.explore.set_halign(Gtk.Align.START)
        self.explore.set_margin_top(8)
        self.cover = pack(self.banner, Gtk.Image(valign=Gtk.Align.CENTER))
        self.cover.set_no_show_all(True)
        self.quick = pack(self.landing, Gtk.Box(spacing=8, name="quick"))
        self.set_shortcuts(study.read(self.database, "settings"))
        self.section = pack(self.landing, Gtk.Box(spacing=8))
        self.recent_heading = pack(self.section, label("", "heading", True), True)
        self.suggest = pack(self.section, styled(action("Sugestões", lambda: self.show_catalog(5)), "link"))
        self.suggest.set_no_show_all(True)
        self.suggest.set_tooltip_text("Outras leituras das especialidades que você consultou")
        pack(self.section, styled(action("Ver histórico", lambda: self.show_catalog(3)), "link"))
        self.recent = pack(self.landing, Gtk.Box(orientation=VERT))
        self.recent.set_name("recent")

    def set_shortcuts(self, prefs):
        self.shortcuts = prefs["shortcuts"]
        for child in self.quick.get_children():
            child.destroy()
        for index, key in enumerate(self.shortcuts):
            title = reading_tools.SHORTCUTS[key]
            hint = f"Alt+{index + 1}"
            content = Gtk.Box(spacing=6)
            pack(content, label(hint, "hint"))
            pack(content, label(title, trim=True), True)
            button = action(title, lambda i=index: self.launch_shortcut(i), content)
            button.set_tooltip_text(title + " · " + hint)
            pack(self.quick, styled(button, "link"), True)
        self.edit_button = pack(self.quick, styled(action("Editar", self.edit_shortcuts), "link"))
        self.edit_button.set_tooltip_text("Editar atalhos e histórico")
        self.quick.show_all()

    def edit_shortcuts(self):
        try:
            prefs = reading_tools.edit_shortcuts(self)
        except (ValueError, sqlite3.Error):
            self.status.set_text("Não foi possível salvar os atalhos.")
            return
        if prefs:
            self.set_shortcuts(prefs)
            self.show_home()
            self.edit_button.grab_focus()

    def launch_shortcut(self, index):
        key = self.shortcuts[index]
        if key == "search":
            self.show_home()
            self.query.grab_focus()
        elif key in ("practice", "clinical", "learning"):
            self.open_workbench("exams" if key == "practice" else key)
        elif key == "wifi":
            self.open_settings("network")
        elif key == "calculator":
            self.calculate()
        elif key == "updates":
            self.update()
        else:
            self.show_catalog({"cards": 2, "history": 3, "saved": 1}[key])

    def resize_layout(self, _window, area):
        large = area.width >= 1000 and area.height >= 620
        narrow = area.width < 745
        tiny = area.width < 540
        key = (large, narrow, tiny)
        if key == self.layout:
            return
        self.layout = key
        self.large = large
        self.side.set_size_request(222 if large else 186, -1)
        self.side.set_visible(not narrow and not self.collapsed)
        self.apply_style()
        self.landing.set_spacing(9 if large else 4)
        self.landing.set_margin_start(38 if large else 20)
        self.landing.set_margin_end(38 if large else 20)
        self.landing.set_margin_top(16 if large else 6)
        self.landing.set_margin_bottom(12)
        self.intro.set_margin_top(26 if large else 8)
        self.intro.set_margin_bottom(27 if large else 11)
        if not self.lean:
            self.cover.set_from_pixbuf(visual.pixbuf("cover", "", 144 if large else 102))
        self.fit_header()
        self.free.set_visible(not tiny)
        self.table.get_column(0).set_visible(not tiny)

    def fit_header(self):
        if self.layout:
            _, narrow, tiny = self.layout
            visible = self.side.get_visible()
            self.cover.set_visible(not self.lean and not tiny and not (narrow and visible))
            self.small_logo.set_visible(not visible)
            self.gear.set_visible(not visible)
            self.smaller.set_visible(not tiny and not (narrow and visible))
            self.bigger.set_visible(not tiny and not (narrow and visible))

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
        # Fetch only the three visible entries. Build the full tree model on demand.
        self.store.clear()
        data = summary if summary is not None else panel.summary(self.database, home=True)
        self.rows = data["entries"]
        self.subtitle.set_text(f'{data["total"]} documentos   ·   {len(self.specialties)} especialidades')
        mode = " · Modo leve" if self.lean else ""
        self.status.set_text("AEGIS " + __version__ + mode + "    ·    Uso educacional")
        for child in self.recent.get_children():
            child.destroy()
        self.suggest.set_visible(bool(data["recent"]))
        heading = "Leituras recentes" if data["recent"] else "Sugestões de leitura"
        self.recent_heading.set_text("Continuar estudando" if data["progress"] else heading)
        for index, item in enumerate(self.rows):
            row = Gtk.Box(spacing=13)
            if not self.lean:
                pack(row, visual.icon("read", "#72988c" if self.theme["theme"] == "dark" else "#4a786d", 20))
            content = pack(row, Gtk.Box(orientation=VERT, spacing=3), True)
            pack(content, label(item["title"], "heavy", True))
            detail = item["category"]
            if item["id"] in data["progress"]:
                detail = f'≈ {data["progress"][item["id"]]:.0%} lido   ·   {detail}'
            pack(content, label(detail, "hint", True))
            if not self.lean:
                pack(row, visual.icon("next", "#8a9691", 15))
            entry = action(item["title"], lambda i=index: self.open_row(i), row)
            entry.set_tooltip_text(item["title"])
            pack(self.recent, styled(entry, "row"))
        self.recent.show_all()
        self.start_scroll.get_vadjustment().set_value(0)
        self.explore.grab_focus()

    def show_catalog(self, mode=0, category=""):
        self.query.set_text("")
        self.mode, self.category = mode, category
        self.folder = None
        self.search(True)

    def current_mode(self):
        return self.mode

    def suggest_titles(self, *_):
        from contextlib import closing
        from . import learning, library
        self.hints.clear()
        term = self.query.get_text().strip()
        if not self.query.has_focus() or len(term) < 2:
            return
        try:
            with closing(library.connect(self.database)) as db:
                for title in learning.search_terms(db, term):
                    self.hints.append([title])
            self.query.get_completion().complete()
        except sqlite3.Error:
            self.hints.clear()

    def search(self, focus=False):
        self.return_home = False
        self.stack.set_visible_child_name("catalog")
        self.highlight(self.category or self.mode)
        super().search(focus)
        if focus and self.rows and self.query.get_text().strip():
            try:
                study.change(self.database, dict(action="search", term=self.query.get_text()))
            except (ValueError, sqlite3.Error):
                pass
        title = self.category or MODES[self.mode]
        if self.mode == 1 and self.folder is not None:
            title += "  /  " + (self.folder or "Sem pasta")
        self.title.set_text(f"{title}  ·  {len(self.rows)}")
        self.title.set_tooltip_text(title)
        self.empty.set_visible(not self.rows)
        if not self.rows:
            message = "Nenhum resultado. Altere a busca ou selecione Acervo."
            if not self.query.get_text():
                message = {1: "Use Favoritar ou Organizar durante a leitura.",
                           4: "Na leitura, escolha Organizar e marque Revisar depois.",
                           5: "Abra fichas com o histórico ativado para receber sugestões."}.get(self.mode, message)
            self.empty.set_text(message)
            self.empty.set_tooltip_text(message)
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

    def open_workbench(self, section):
        from .workbench import Workbench
        self.last_focus = self.get_focus()
        self.last_status = self.status.get_text()
        work = Workbench(self, section)
        self.areas.add_named(work, "workbench")
        work.show_all()
        self.areas.set_visible_child_name("workbench")
        self.status.set_text("Uso educacional · revisão clínica pendente · Esc para voltar")
        work.open()

    def close_workbench(self):
        work = self.areas.get_visible_child()
        self.areas.set_visible_child_name("library")
        work.destroy()
        self.status.set_text(self.last_status)
        if self.last_focus and self.last_focus.get_mapped():
            self.last_focus.grab_focus()
        else:
            self.query.grab_focus()

    def keys(self, window, event):
        if self.confirm_button is not None:
            return super().keys(window, event)
        key = Gdk.keyval_name(event.keyval)
        ctrl = event.state & Gdk.ModifierType.CONTROL_MASK
        alt = event.state & Gdk.ModifierType.MOD1_MASK
        if self.areas.get_visible_child_name() == "workbench":
            if key == "F10":
                self.close()
                return True
            return self.areas.get_visible_child().key(key)
        if self.areas.get_visible_child_name() == "settings":
            if key == "Escape" or (alt and key in ("s", "S")):
                self.close_settings()
                return True
            if key == "F10":
                if not self.center.busy:
                    self.close()
                return True
            return False
        if key == "F8":
            self.open_workbench("learning")
        elif key in ("F6", "F7"):
            self.open_workbench("exams" if key == "F6" else "clinical")
        elif alt and key in ("1", "2", "3"):
            self.launch_shortcut(int(key) - 1)
        elif alt and key in ("s", "S", "w", "W"):
            self.open_settings("network" if key.lower() == "w" else "appearance")
        elif key == "Escape" and self.stack.get_visible_child_name() != "reader":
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
