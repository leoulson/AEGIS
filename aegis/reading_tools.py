"""On-demand GTK dialogs and reading progress for the local study library."""
import sqlite3

from gi.repository import Gtk, GLib, Pango

from . import study

SHORTCUTS = {
    "cards": "Flashcards", "history": "Histórico", "calculator": "Calculadora",
    "saved": "Favoritos", "search": "Busca", "updates": "Atualizações", "wifi": "Wi-Fi",
}


def _dialog(parent, title, confirm):
    dialog = Gtk.Dialog(title=title, transient_for=parent, modal=True, destroy_with_parent=True)
    dialog.add_button("Cancelar", Gtk.ResponseType.CANCEL)
    dialog.add_button(confirm, Gtk.ResponseType.ACCEPT)
    dialog.set_default_response(Gtk.ResponseType.ACCEPT)
    box = dialog.get_content_area()
    box.set_margin_start(16)
    box.set_margin_end(16)
    box.set_margin_top(14)
    box.set_margin_bottom(14)
    box.set_spacing(9)
    box.add(Gtk.Label(label=title, xalign=0))
    return dialog, box


def _choices(name, choices, active):
    menu = Gtk.ComboBoxText()
    menu.get_accessible().set_name(name)
    for key, text in choices:
        menu.append(key, text)
    menu.set_active_id(active)
    return menu


def edit_shortcuts(window):
    prefs = study.read(window.database, "settings")
    dialog, box = _dialog(window, "Atalhos da tela inicial", "Salvar")
    picks = []
    for i, key in enumerate(prefs["shortcuts"], 1):
        row = Gtk.Box(spacing=16)
        row.add(Gtk.Label(label=f"Alt+{i}"))
        pick = _choices(f"Atalho {i}", SHORTCUTS.items(), key)
        row.pack_start(pick, True, True, 0)
        picks.append(pick)
        box.add(row)
    remember = Gtk.CheckButton(label="Guardar histórico e posição de leitura")
    remember.set_active(prefs["remember"])
    box.add(remember)
    note = Gtk.Label(label="Escolha três ações diferentes.", xalign=0)
    box.add(note)

    def validate(*_):
        valid = len({p.get_active_id() for p in picks}) == 3
        dialog.set_response_sensitive(Gtk.ResponseType.ACCEPT, valid)
        note.set_sensitive(not valid)

    for pick in picks:
        pick.connect("changed", validate)
    validate()
    dialog.show_all()
    try:
        if dialog.run() == Gtk.ResponseType.ACCEPT:
            values = dict(prefs, shortcuts=[p.get_active_id() for p in picks],
                          remember=remember.get_active())
            study.change(window.database, dict(action="settings", value=values))
            return values
    finally:
        dialog.destroy()


def choose_folder(window, current):
    names = study.read(window.database, "organizer")["folders"]
    options = [None, "", *names]
    labels = ["Todos os favoritos", "Sem pasta", *names]
    active = options.index(current) if current in options else 0
    dialog, box = _dialog(window, "Pastas dos favoritos", "Abrir")
    menu = _choices("Escolher pasta", [(str(i), s) for i, s in enumerate(labels)], str(active))
    for cell in menu.get_cells():
        cell.set_property("ellipsize", Pango.EllipsizeMode.END)
        cell.set_property("max-width-chars", 32)
    box.add(menu)
    box.add(Gtk.Label(label="Para criar uma pasta, abra uma leitura e use Organizar.",
                      xalign=0, wrap=True, max_width_chars=40))
    dialog.show_all()
    try:
        if dialog.run() == Gtk.ResponseType.ACCEPT:
            return options[menu.get_active()]
        return current
    finally:
        dialog.destroy()


def organize(window, identifier):
    data = study.read(window.database, "organizer")
    item = next((row for row in data["items"] if row["id"] == identifier), {})
    dialog, box = _dialog(window, "Organizar leitura", "Salvar")
    box.add(Gtk.Label(label="Pasta dos favoritos", xalign=0))
    folders = Gtk.ComboBoxText.new_with_entry()
    for name in data["folders"]:
        folders.append_text(name)
    field = folders.get_child()
    field.get_accessible().set_name("Pasta dos favoritos")
    field.set_max_length(48)
    field.set_placeholder_text("Escolha ou digite o nome da pasta")
    field.set_text(item.get("folder", ""))
    field.set_activates_default(True)
    box.add(folders)
    box.add(Gtk.Label(label="Indicar uma pasta também salva nos favoritos. "
                      "Deixe em branco para retirar da pasta.", xalign=0, wrap=True, max_width_chars=42))
    review = Gtk.CheckButton(label="Revisar depois")
    review.set_active(bool(item.get("review")))
    box.add(review)
    dialog.show_all()
    try:
        if dialog.run() == Gtk.ResponseType.ACCEPT:
            folder = field.get_text().strip()
            study.change(window.database, dict(action="organize", id=identifier, folder=folder,
                                               review=review.get_active()))
            return folder
    finally:
        dialog.destroy()


class Bookmark:
    """Restore after GTK has laid out the text; write once on leaving the reader."""
    def __init__(self, window):
        self.window = window
        self.identifier = self.pending = None
        window.stack.connect("notify::visible-child-name", self.page_changed)
        window.connect("destroy", self.finish)

    def page_changed(self, stack, *_):
        if stack.get_visible_child_name() != "reader":
            self.finish()

    def begin(self, identifier, initial):
        self.initial = initial
        self.identifier = identifier
        if self.initial:
            self.pending = GLib.idle_add(self.restore, priority=GLib.PRIORITY_LOW)

    def restore(self):
        self.pending = None
        view = self.window.text
        adj = self.window.scroll.get_vadjustment()
        # Force a layout of the entire text before computing relative progress.
        buf = view.get_buffer()
        view.get_iter_location(buf.get_end_iter())
        span = adj.get_upper() - adj.get_page_size()
        if span > 0:
            adj.set_value(self.initial * span)
            line, _ = view.get_line_at_y(int(adj.get_value() + adj.get_page_size() / 2))
            buf.place_cursor(line)
        return False

    def finish(self, *_):
        identifier, self.identifier = self.identifier, None
        if self.pending is not None:
            GLib.source_remove(self.pending)
            self.pending = None
            return
        if not identifier:
            return
        adj = self.window.scroll.get_vadjustment()
        span = adj.get_upper() - adj.get_page_size()
        if span <= 0:
            return
        position = max(0.0, min(1.0, adj.get_value() / span))
        if abs(self.initial - position) * span < 1:
            return
        try:
            study.change(self.window.database, dict(action="position", id=identifier, position=position))
        except (sqlite3.Error, ValueError, OSError):
            self.window.status.set_text("Não foi possível salvar a posição de leitura.")
