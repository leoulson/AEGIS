"""Small GTK3 client for the on-device SQLite catalog, without a web process."""
from contextlib import closing
import os
import sqlite3
import time
from . import startup, panel

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango
from . import __version__, library, lookup, study, reading_tools, medication as med

CSS = b"""
window, dialog, textview text {background:#f1f6f4; color:#142f32;}
#bar, #bar label {background:#123d40; color:white;}
#brand {font-size:18px; font-weight:bold; letter-spacing:3px;}
#bar button {background:#205457; color:white; border:none; box-shadow:none; text-shadow:none;}
#bar button:hover {background:#116664;}
#bar button:focus, button:focus, entry:focus {box-shadow:inset 0 0 0 2px #f4af4f;}
treeview {background:#ffffff; color:#183a3b;}
treeview:selected {background:#146666; color:white;}
treeview.view { -GtkTreeView-vertical-separator:12; }
textview {font-size:16px;}
#status {color:#265958; padding:3px;}
"""


def button(label, action):
    b = Gtk.Button.new_with_mnemonic(label)
    b.connect("clicked", lambda *_: action())
    return b


def combo(labels):
    field = Gtk.ComboBoxText()
    for label in labels:
        field.append_text(label)
    field.set_active(0)
    return field


def text_area():
    view = Gtk.TextView(editable=False, cursor_visible=True, wrap_mode=Gtk.WrapMode.WORD_CHAR,
                        left_margin=14, right_margin=14, top_margin=10, bottom_margin=10,
                        pixels_below_lines=4)
    scroll = Gtk.ScrolledWindow()
    scroll.add(view)
    return scroll, view


def message(parent, content):
    dialog = Gtk.MessageDialog(transient_for=parent, modal=True, buttons=Gtk.ButtonsType.OK,
                               text=content)
    dialog.run()
    dialog.destroy()


class Calculator(Gtk.Dialog):
    def __init__(self, parent):
        super().__init__(title="Calculadora · uso educacional", transient_for=parent, modal=True)
        w, h = parent.get_size()
        self.set_default_size(min(720, w-36), min(620, h-48))
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.get_content_area().pack_start(scroll, True, True, 0)
        form = Gtk.Grid(column_spacing=10, row_spacing=7, margin=14)
        scroll.add(form)
        self.fields = {}
        self.rows = {}

        def label(text):
            return Gtk.Label(label=text, xalign=0, wrap=True, max_width_chars=52, hexpand=True)

        def field(name, caption, options=None):
            item = combo(options) if options else Gtk.Entry(max_length=16)
            row = len(self.fields) + 1
            title = label(caption)
            form.attach(title, 0, row, 1, 1)
            form.attach(item, 1, row, 1, 1)
            self.fields[name] = item
            self.rows[name] = (title, item)
            item.connect("changed", self.changed)

        form.attach(label("Somente para estudo. Confira a prescrição, a bula e as unidades. "
                          "Nenhum dado informado aqui é gravado."), 0, 0, 2, 1)
        field("drug", "Modo", ["Dose prescrita", *med.DRUGS.values()])
        field("adult", "População", ["Menor de 18 anos", "Adulto"])
        field("age", "Idade em meses")
        field("weight", "Peso em kg")
        field("unit", "Unidade", list(med.UNITS.values()))
        field("dose", "Dose prescrita")
        field("choice", "Ibuprofeno · dose prescrita", ["Selecione"])
        field("frequency", "Tomadas em 24 h", ["Selecione", "1", "2", "3", "4", "6"])
        field("strength", "Rótulo · mg (opcional)")
        field("volume", "Rótulo · mL (opcional)")
        self.source = label("")
        self.special = Gtk.CheckButton()
        self.special.add(label("Há condições especiais, alergia, interação, gestação ou necessidade de ajuste."))
        self.reviewed = Gtk.CheckButton()
        self.reviewed.add(label("Conferi indicação, via, precauções e outros medicamentos. O caso está no escopo."))
        for row, widget in enumerate((self.source, self.special, self.reviewed), 11):
            form.attach(widget, 0, row, 2, 1)
        self.special.connect("toggled", lambda *_: self.reviewed.set_active(False))
        self.add_button("Fechar", Gtk.ResponseType.CLOSE)
        self.get_action_area().pack_start(button("_Calcular", self.compute), False, False, 0)
        self.band = None
        self.show_all()
        self.changed(self.fields["drug"])
        self.fields["drug"].grab_focus()

    def drug(self):
        return ["", *med.DRUGS][self.fields["drug"].get_active()]

    def changed(self, widget):
        self.reviewed.set_active(False)
        f = self.fields
        drug = self.drug()
        if widget == f["drug"]:
            for name in ("dose", "strength", "volume"):
                f[name].set_text("")
            f["frequency"].set_active(0)
            f["choice"].set_active(0)
            self.special.set_active(False)
        if widget == f["unit"]:
            f["dose"].set_text("")
        for key, visible in (("dose", not drug), ("unit", not drug), ("choice", drug == "ibuprofen"),
                             ("frequency", drug != "cetirizine")):
            for item in self.rows[key]:
                item.set_visible(visible)
        for item in (self.source, self.reviewed, self.special):
            item.set_visible(bool(drug))
        if drug:
            s = med.SOURCES[drug]
            self.source.set_text("\n".join((s["indication"], s["summary"], s["cautions"], s["name"],
                                           s["dateKind"] + " · " + (s["updated"] or "não informada"),
                                           "Consulta · " + s["consulted"], s["url"])))
            self.source.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        try:
            older = med.number(f["age"].get_text(), "idade", True) >= 144
        except ValueError:
            older = False
        if self.band != older:
            self.band = older
            choice = f["choice"]
            choice.remove_all()
            choice.append_text("Selecione")
            for item in (("200 mg/dose", "400 mg/dose") if older else ("5 mg/kg/dose", "10 mg/kg/dose")):
                choice.append_text(item)
            choice.set_active(0)

    def result(self):
        f = self.fields
        data = {name: item.get_text() for name, item in f.items() if isinstance(item, Gtk.Entry)}
        return med.calculate(**data, adult=f["adult"].get_active() == 1,
                             unit=list(med.UNITS)[f["unit"].get_active()], drug=self.drug(),
                             choice=f["choice"].get_active_text().split()[0],
                             frequency=f["frequency"].get_active_text(),
                             special=self.special.get_active(), reviewed=self.reviewed.get_active())

    def compute(self):
        try:
            result = self.result()
        except ValueError as exc:
            result = str(exc)
        message(self, result)


class Window(Gtk.Window):
    is_modern = False

    def __init__(self, database, updater, safe=False):
        super().__init__(title="AEGIS · Biblioteca offline")
        self.confirm_button = None
        self.database, self.updater, self.safe = database, updater, safe
        screen = self.get_screen()
        self.set_default_size(min(800, screen.get_width()), min(480, screen.get_height()))
        self.connect("key-press-event", self.keys)
        self.category = ""
        self.folder = None
        self.build()

    def build(self):
        self.set_name("aegis")
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.add(outer)
        header = Gtk.Box(spacing=5, name="bar")
        outer.pack_start(header, False, False, 0)
        from .visual import brand
        self.logo = brand(88)
        self.logo.set_margin_start(9)
        self.logo.set_margin_end(5)
        header.pack_start(self.logo, False, False, 0)
        for title, action in (("_Acervo", self.home), ("_Cálculo", self.calculate),
                              ("At_ualizar", self.update), ("_Sair", self.close)):
            header.pack_start(button(title, action), False, False, 0)
        self.status = Gtk.Label(xalign=0, name="status", margin_start=8, ellipsize=Pango.EllipsizeMode.END)
        outer.pack_end(self.status, False, False, 0)
        self.stack = Gtk.Stack()
        outer.pack_start(self.stack, True, True, 0)
        catalog = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_start=8, margin_end=8)
        self.stack.add_named(catalog, "catalog")
        row = Gtk.Box(spacing=6)
        catalog.pack_start(row, False, False, 0)
        self.filter = combo(["Todo o acervo", "Favoritos", "Flashcards", "Histórico", "Revisar depois", "Sugestões"])
        self.filter.connect("changed", lambda *_: self.search())
        row.pack_start(self.filter, False, False, 0)
        self.query = Gtk.Entry(placeholder_text="Buscar no acervo · Ctrl+K", max_length=512)
        self.query.connect("activate", lambda *_: self.search(True))
        row.pack_start(self.query, True, True, 0)
        row.pack_end(button("_Buscar", lambda: self.search(True)), False, False, 0)
        self.folder_button = button("_Pastas", self.choose_folder)
        self.folder_button.set_no_show_all(True)
        row.pack_start(self.folder_button, False, False, 0)
        self.build_pages(catalog)
        self.search()

    def build_pages(self, catalog):
        self.review_bar = Gtk.Box(spacing=7)
        self.review_blurb = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.session_button = button("Sessão ráp_ida", self.start_session)
        self.session_button.get_style_context().add_class("primary")
        self.review_bar.add(self.session_button)
        self.review_bar.pack_start(self.review_blurb, True, True, 0)
        self.review_bar.add(button("_Desempenho", self.performance))
        self.review_bar.show_all()
        self.review_bar.hide()
        self.review_bar.set_no_show_all(True)
        catalog.pack_start(self.review_bar, False, False, 0)
        self.store = Gtk.ListStore(str, str)
        self.table = Gtk.TreeView(model=self.store, headers_visible=False)
        self.table.set_enable_search(False)
        for index in (0, 1):
            cell = Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END)
            column = Gtk.TreeViewColumn("", cell, text=index)
            column.set_expand(index == 1)
            column.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
            column.set_fixed_width(155 if index == 0 else 240)
            self.table.append_column(column)
        self.table.connect("row-activated", lambda tree, path, col: self.open_row(path[0]))
        scroll = Gtk.ScrolledWindow()
        scroll.add(self.table)
        catalog.pack_start(scroll, True, True, 0)
        reader = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.stack.add_named(reader, "reader")
        self.actions = Gtk.Box(spacing=6, margin_start=8)
        reader.pack_start(self.actions, False, False, 0)
        self.scroll, self.text = text_area()
        reader.pack_start(self.scroll, True, True, 0)
        self.bookmark = reading_tools.Bookmark(self)

    def choose_folder(self):
        try:
            self.folder = reading_tools.choose_folder(self, self.folder)
        except (ValueError, sqlite3.Error):
            self.status.set_text("Não foi possível listar as pastas.")
            return
        self.search(True)

    def keys(self, window, event):
        key = Gdk.keyval_name(event.keyval)
        if self.confirm_button is not None:
            if key in ("Return", "KP_Enter"):
                self.confirm_button.clicked()
            elif key in ("Escape", "F10"):
                self.close()
            return True
        if key == "Escape" and self.stack.get_visible_child_name() == "reader":
            self.home()
        elif key in ("k", "K") and event.state & Gdk.ModifierType.CONTROL_MASK:
            self.home()
            self.query.grab_focus()
            self.query.select_region(0, -1)
        elif key == "F2":
            self.calculate()
        elif key == "F10":
            self.close()
        else:
            return False
        return True

    def current_mode(self):
        return self.filter.get_active()

    def result_status(self):
        return (f"{len(self.rows)} itens  ·  Enter abre  ·  F2 cálculo  ·  F10 sair  ·  "
                + ("Modo seguro" if self.safe else "GTK " + __version__))

    def search(self, focus=False):
        mode = self.current_mode()
        self.review_bar.set_visible(mode == 2)
        term = self.query.get_text().strip()
        self.folder_button.set_visible(mode == 1)
        self.store.clear()
        self.rows = []
        try:
            if mode in (4, 5) or (mode == 1 and self.folder is not None):
                data = study.read(self.database, "organizer")
                if mode == 1:
                    rows = [r for r in data["items"] if r["saved"] and r["folder"] == self.folder]
                elif mode == 4:
                    rows = [r for r in data["items"] if r["review"]]
                else:
                    rows = data["suggestions"]
                if term:
                    with closing(library.connect(self.database)) as db:
                        matches = {r["id"] for r in lookup.find(db, term, 500)}
                    rows = [r for r in rows if r["id"] in matches]
                self.rows = rows
            elif mode in (2, 3):
                if mode == 2:
                    overview = reading_tools.review_summary(study.read(self.database, "reviews"))
                    self.review_blurb.set_text(overview)
                    self.review_blurb.set_tooltip_text(overview)
                words = lookup.fold(term).split()
                rows = panel.flashcards(self.database) if mode == 2 else study.read(self.database, "history")
                if not words:
                    self.rows = rows
                for item in rows if words else ():
                    title = lookup.fold(item["title"] + " " + item["category"])
                    if all(word in title for word in words):
                        self.rows.append(item)
            else:
                with closing(library.connect(self.database)) as db:
                    self.rows = lookup.find(db, term, 500, category=self.category, saved=mode == 1)
        except (ValueError, sqlite3.Error) as exc:
            self.status.set_text(str(exc))
            return
        for item in self.rows:
            self.store.append([item["category"], ("★  " if item["saved"] else "") + item["title"]])
        self.status.set_text(self.result_status())
        if self.rows:
            self.table.set_cursor(0)
            if focus:
                self.table.grab_focus()

    def home(self):
        previous = self.table.get_cursor()[0]
        self.stack.set_visible_child_name("catalog")
        self.search()
        if previous is not None and self.rows:
            self.table.set_cursor(min(previous[0], len(self.rows)-1))
            self.table.grab_focus()
        else:
            self.query.grab_focus()

    def open_row(self, index):
        self.open_item(self.rows[index])

    def performance(self):
        try:
            reading_tools.performance(self)
        except (ValueError, sqlite3.Error):
            self.status.set_text("Não foi possível consultar as avaliações.")

    def start_session(self):
        try:
            queue = reading_tools.choose_session(self)
            if queue:
                self.open_item(queue[0], queue)
        except (ValueError, sqlite3.Error):
            self.status.set_text("Não foi possível iniciar a sessão.")

    def open_item(self, item, queue=None, index=0):
        doc = library.read(self.database, item["id"], view="text")
        if not doc:
            return self.home()
        if self.current_mode() == 2:
            content = panel.card_text(self.database, item)
            if content is None:
                self.home()
                self.status.set_text("A ficha mudou. Selecione novamente o cartão.")
                return
            item = dict(item, **dict(content))
        self.bookmark.finish()
        if "question" not in item:
            opened = study.change(self.database, dict(action="open", id=item["id"]))
        for child in self.actions.get_children():
            child.destroy()
        self.actions.pack_start(button("_Voltar · Esc", self.home), False, False, 0)

        def display(body):
            buf = self.text.get_buffer()
            buf.set_text(doc["title"] + "\n\n" + body)
            buf.place_cursor(buf.get_start_iter())
            self.text.scroll_to_iter(buf.get_start_iter(), 0, True, 0, 0)
            self.text.grab_focus()

        def favorite():
            library.favorite(self.database, doc["id"], not doc["saved"])
            doc["saved"] = not doc["saved"]
            star.set_label("Remover favorito" if doc["saved"] else "Favoritar")

        def organize():
            try:
                folder = reading_tools.organize(self, doc["id"])
            except (ValueError, sqlite3.Error) as exc:
                message(self, str(exc))
                return
            if folder:
                doc["saved"] = True
                star.set_label("Remover favorito")
            if folder is not None:
                self.status.set_text("Organização salva   ·   Esc para voltar")

        def grade(value):
            try:
                result = study.change(self.database, dict(action="grade", id=item["id"],
                                                           digest=item["digest"], grade=value))
            except (ValueError, sqlite3.Error):
                self.status.set_text("Avaliação não salva. Volte e abra o cartão novamente.")
                return
            if queue and index + 1 < len(queue):
                self.open_item(queue[index + 1], queue, index + 1)
                return
            self.home()
            due = time.strftime("%d/%m às %H:%M", time.localtime(result["due_at"]))
            notice = "Sessão concluída" if queue else "Avaliação salva"
            self.status.set_text(f"{notice}   ·   Rever este cartão em {due}")

        def reveal():
            answer.destroy()
            star.destroy()
            display(item["question"] + "\n\n" + item["answer"] + "\n\n" + doc["body"])
            for title, value in (("_Errei", "again"), ("Di_fícil", "hard"), ("_Bom", "known"), ("Fáci_l", "easy")):
                self.actions.add(button(title, lambda v=value: grade(v)))
            self.actions.show_all()

        star = button("Remover favorito" if doc["saved"] else "Favoritar", favorite)
        self.actions.add(star)
        if "question" in item:
            answer = button("_Resposta", reveal)
            self.actions.add(answer)
        else:
            self.actions.add(button("_Organizar", organize))
        self.stack.set_visible_child_name("reader")
        progress = f"Cartão {index + 1}/{len(queue)}   ·   " if queue else ""
        self.status.set_text(progress + "Uso educacional · revisão clínica pendente · Esc para voltar")
        self.actions.show_all()
        display(item.get("question", doc["body"]))
        if "question" not in item:
            self.bookmark.begin(doc["id"], opened.get("position", 0.0))

    def calculate(self):
        dialog = Calculator(self)
        dialog.run()
        dialog.destroy()

    def select_file(self, folder=False):
        chooser = Gtk.FileChooserDialog(title="Pasta da atualização" if folder else "Pacote de fichas",
            transient_for=self, action=Gtk.FileChooserAction.SELECT_FOLDER if folder else Gtk.FileChooserAction.OPEN)
        chooser.add_buttons("Cancelar", Gtk.ResponseType.CANCEL, "Selecionar", Gtk.ResponseType.OK)
        chooser.set_local_only(True)
        if not folder:
            matches = Gtk.FileFilter()
            matches.set_name("Fichas JSON")
            matches.add_pattern("*.json")
            chooser.add_filter(matches)
        try:
            if chooser.run() == Gtk.ResponseType.OK:
                return chooser.get_filename()
        finally:
            chooser.destroy()

    def update(self):
        dialog = Gtk.Dialog(title="Atualizações do aplicativo", transient_for=self, modal=True)
        status = Gtk.Label(wrap=True, max_width_chars=46, margin=10, xalign=0)
        log = Gtk.Label(wrap=True, max_width_chars=46, margin=10, xalign=0)
        details = Gtk.Expander(label="Histórico de atualizações", margin=8)
        details.add(log)
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        panel.pack_start(status, False, False, 0)
        media = button("Atualizar pelo pendrive", lambda: dialog.response(4))
        cards_button = button("Importar fichas JSON", lambda: dialog.response(5))
        panel.pack_start(media, False, False, 4)
        panel.pack_start(cards_button, False, False, 4)
        panel.pack_start(details, False, False, 0)
        scroll = Gtk.ScrolledWindow(min_content_width=430, min_content_height=205)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.add(panel)
        dialog.get_content_area().pack_start(scroll, True, True, 0)
        dialog.add_button("Fechar", Gtk.ResponseType.CLOSE)
        auto = Gtk.CheckButton(label="Verificar automaticamente ao abrir e a cada 6 h")
        auto.set_active(self.updater.auto)
        auto.set_sensitive(self.updater.installed)
        auto.connect("toggled", lambda w: self.updater.request("enable" if w.get_active() else "disable"))
        dialog.get_content_area().add(auto)
        cancel = dialog.add_button("Cancelar", 1)
        check = dialog.add_button("Verificar", 2)
        apply = dialog.add_button("Instalar e reabrir", 3)

        def poll():
            data = self.updater.request("status")
            text = "AEGIS " + __version__ + " · apenas aplicativo\n" + data["message"]
            media.set_sensitive(data["installed"] and not data["busy"] and not data["pending"]
                                and not data["blocked"])
            cards_button.set_sensitive(not data["busy"] and not data["pending"])
            preview = data.get("preview")
            check.set_label("Baixar" if preview and not data["busy"] else "Verificar")
            if preview and not data["busy"]:
                sign = "Manifesto assinado" if preview["signed"] else "Sem assinatura oficial"
                text += f'\nv{preview["release"]} · {preview["size"]/1024:.1f} KiB · {sign}'
            if data.get("pending") and data.get("size"):
                sign = "Assinatura Ed25519 verificada" if data["signed"] else "Sem assinatura oficial"
                text += f'\nv{data["release"]} · {data["size"]/1024:.1f} KiB · {sign}'
            if data.get("notes"):
                text += "\n\nNovidades · " + data["notes"]
            if status.get_text() != text:
                status.set_text(text)
            rows = [f"{r['date'][:10]} · v{r['version']} · {r['event']}" for r in data.get("history", [])]
            events = "\n".join(rows) or "Nenhuma atualização registrada."
            if events != log.get_text():
                log.set_text(events)
            check.set_sensitive(not data["busy"] and not data["pending"])
            apply.set_sensitive(data["pending"] and not data["blocked"])
            cancel.set_sensitive(bool(data["pending"] or data["busy"] or preview))
            return True

        poll()
        source = GLib.timeout_add(500, poll)
        dialog.show_all()
        try:
            while True:
                action = dialog.run()
                if action in (4, 5):
                    from pathlib import Path
                    from . import cards
                    path = self.select_file(folder=action == 4)
                    if not path:
                        continue
                    try:
                        if action == 4:
                            self.updater.prepare_media(Path(path))
                        else:
                            if not Path(path).is_file():
                                raise ValueError("Selecione um arquivo JSON local.")
                            package = cards.load(path)
                            prompt = Gtk.MessageDialog(transient_for=dialog, modal=True, text="Atualizar fichas?")
                            prompt.format_secondary_text(
                                f'{package["package"]} · versão {package["version"]} · {len(package["cards"])} fichas. '
                                'Use somente material de origem confiável. Este JSON não possui assinatura. '
                                'Uma cópia do acervo será salva antes de atualizar.')
                            prompt.add_buttons("Cancelar", Gtk.ResponseType.CANCEL, "Importar", Gtk.ResponseType.OK)
                            accepted = prompt.run() == Gtk.ResponseType.OK
                            prompt.destroy()
                            if accepted:
                                with library.exclusive(self.database.with_suffix(".lock")):
                                    changed = library.import_cards(self.database, package)
                                message(dialog, f"{changed} fichas alteradas. Reabra o AEGIS para atualizar o painel.")
                    except (ValueError, OSError, RuntimeError, sqlite3.Error) as error:
                        message(dialog, str(error))
                    continue
                if action not in (1, 2, 3):
                    break
                if action == 2:
                    self.updater.request("check" if check.get_label() == "Baixar" else "consultar")
                else:
                    self.updater.request({1:"cancel", 3:"apply"}[action])
                if action == 3:
                    self.close()
                    break
                poll()
        finally:
            GLib.source_remove(source)
            dialog.destroy()


def splash():
    window = Gtk.Window(type=Gtk.WindowType.POPUP)
    window.set_position(Gtk.WindowPosition.CENTER_ALWAYS)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15, margin=30)
    window.add(box)
    from .visual import brand
    palette = Gtk.CssProvider()
    palette.load_from_data(b"""
        window {background:#16332e;}
        label {color:#fff8ed; font:14px Sans;}
        progressbar trough {min-height:5px;background:#35514b;border:0;}
        progressbar progress {min-height:5px;background:#f58b44;border:0;}
    """)
    box.add(brand(166))
    mode = "Modo leve" if os.getenv("AEGIS_LEAN") == "1" else "Biblioteca offline"
    edition = Gtk.Label(label=f"{mode}  ·  {__version__}")
    box.add(edition)
    label = Gtk.Label()
    box.add(label)
    bar = Gtk.ProgressBar()
    bar.set_size_request(302, -1)
    box.add(bar)
    for widget in (window, edition, label, bar):
        widget.get_style_context().add_provider(palette, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    window.show_all()

    def step(value, title):
        if value == 1:
            window.destroy()
        else:
            label.set_text(title)
            bar.set_fraction(value)
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
    step(0, "Verificando os pacotes locais…")
    return step


def main(database, updater, ready, kiosk):
    if not Gtk.init_check()[0]:
        raise RuntimeError("Sem conexão com X11.")
    safe = os.getenv("AEGIS_SAFE") == "1"
    # A 0.4.2 OS can still request its original safe UI after an app-only update.
    classic = os.getenv("AEGIS_CLASSIC", "1" if safe else "0") == "1"
    if classic and not safe:
        css = Gtk.CssProvider()
        css.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, 600)
    Gtk.Settings.get_default().set_property("gtk-enable-animations", False)
    if classic:
        window = Window(database, updater, safe)
    else:
        from .dashboard import Dashboard
        window = Dashboard(database, updater, safe)
    window.connect("destroy", lambda *_: Gtk.main_quit())
    if kiosk and not safe:
        window.fullscreen()
    if safe:
        screen = Gdk.Screen.get_default()
        window.set_decorated(False)
        window.move(0, 0)
        if classic:
            window.resize(min(800, screen.get_width()), min(480, screen.get_height()))
        else:
            window.resize(screen.get_width(), screen.get_height())
            change = screen.connect("size-changed", lambda s: window.resize(s.get_width(), s.get_height()))
            window.connect("destroy", lambda *_: screen.disconnect(change))
    watched = os.getenv("AEGIS_WATCH") == "1" and bool(os.getenv("AEGIS_STAGE"))
    ask = watched and os.getenv("AEGIS_CONFIRM") == "1"
    sources = []
    painted = False

    def accept():
        if not painted:
            return
        if window.confirm_button:
            window.confirm_button.destroy()
            window.confirm_button = None
            for child in window.get_child().get_children():
                child.set_sensitive(True)
            (window.explore if window.is_modern else window.query).grab_focus()
        if watched:
            startup.pulse()
            sources.append(GLib.timeout_add_seconds(3, startup.pulse))
        # Never start an automatic download before the first visible frame
        # or while waiting for the operator to confirm the display.
        updater.request("tick")
        sources.append(GLib.timeout_add_seconds(30, lambda: bool(updater.request("tick"))))
        ready()

    if ask:
        box = window.get_child()
        for child in box.get_children():
            child.set_sensitive(False)
        window.confirm_button = button("Vídeo visível? Pressione Enter para continuar", accept)
        window.confirm_button.set_name("confirm")
        box.pack_start(window.confirm_button, False, False, 0)
        box.reorder_child(window.confirm_button, 0)

    def first_frame(clock):
        nonlocal painted
        if not window.get_mapped():
            return
        clock.disconnect(paint_id)
        painted = True
        if ask:
            startup.mark("PAINT")
            deadline = time.monotonic() + int(os.getenv("AEGIS_SECONDS", "45"))

            def countdown():
                if window.confirm_button is None:
                    return False
                left = max(0, int(deadline - time.monotonic() + .99))
                window.confirm_button.set_label(f"Vê a biblioteca? Enter confirma · Voltar ao menu em {left} s")
                return True

            countdown()
            # Stop the timer when the window closes or the user confirms.
            def update_label():
                if not countdown():
                    sources.remove(timer)
                    return False
                return True
            timer = GLib.timeout_add(500, update_label)
            sources.append(timer)
        else:
            GLib.idle_add(accept)

    window.show_all()
    clock = window.get_frame_clock()
    paint_id = clock.connect_after("after-paint", first_frame)
    window.queue_draw()
    initial = window.explore if window.is_modern else window.query
    (window.confirm_button or initial).grab_focus()
    if safe:
        window.get_window().focus(Gdk.CURRENT_TIME)
    Gtk.main()
    for source in sources:
        GLib.source_remove(source)
    if not painted:
        clock.disconnect(paint_id)
    return 0
