"""Local learning notes and activity. Never collect patient information."""
from contextlib import closing
from datetime import date, timedelta
from tempfile import NamedTemporaryFile

from . import library


def migrate(db):
    db.execute("""CREATE TABLE IF NOT EXISTS learning_notes (
        doc TEXT PRIMARY KEY, note TEXT NOT NULL, highlight TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS learning_goal (
        id INTEGER PRIMARY KEY, goal INTEGER NOT NULL CHECK(goal BETWEEN 1 AND 100))""")


def read(path):
    today = date.today()
    week = [today - timedelta(days=i) for i in reversed(range(7))]
    with closing(library.connect(path)) as db:
        db.execute("BEGIN")
        goal = db.execute("SELECT goal FROM learning_goal WHERE id=1").fetchone()
        days = dict(db.execute("SELECT day,answers FROM review_days WHERE day BETWEEN ? AND ?",
                               (week[0].isoformat(), today.isoformat())))
        docs = db.execute("""SELECT d.id,d.title,coalesce(n.note,'') AS note,
            coalesce(n.highlight,'') AS highlight FROM documents d
            JOIN cards c USING(id) LEFT JOIN learning_notes n ON d.id=n.doc
            ORDER BY n.doc IS NULL,d.title""")
        return dict(goal=goal[0] if goal else 5, items=[dict(row) for row in docs],
                    week=[dict(day=d.strftime("%d/%m"), count=days.get(d.isoformat(), 0)) for d in week])


def save(path, doc, note, highlight, goal):
    if (not isinstance(doc, str) or not isinstance(note, str) or len(note) > 1500
            or not isinstance(highlight, str) or len(highlight) > 240
            or not (note.replace("\n", "").isprintable() and highlight.isprintable())
            or type(goal) is not int or not 1 <= goal <= 100):
        raise ValueError("Use uma meta de 1 a 100, destaque de até 240 e nota de até 1.500 caracteres.")
    with closing(library.connect(path, "rw")) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM cards WHERE id=?", (doc,)).fetchone():
            raise ValueError("Ficha ausente.")
        db.execute("INSERT OR REPLACE INTO learning_goal VALUES (1,?)", (goal,))
        if note.strip() or highlight.strip():
            db.execute("INSERT OR REPLACE INTO learning_notes VALUES (?,?,?)", (doc, note, highlight))
        else:
            db.execute("DELETE FROM learning_notes WHERE doc=?", (doc,))
    return {"ok": True}


def export(path):
    data = read(path)
    lines = ["AEGIS · Meu caderno", "Meta diária de revisões · " + str(data["goal"])]
    lines.extend(f'{d["day"]} · {d["count"]}' for d in data["week"])
    for item in data["items"]:
        if item["note"] or item["highlight"]:
            lines.extend(("", item["title"], item["highlight"], item["note"]))
    with NamedTemporaryFile(mode="w", dir=path.parent, prefix="caderno-", suffix=".txt",
                            encoding="utf-8", delete=False) as stream:
        stream.write("\n".join(lines) + "\n")
    return {"file": stream.name}


def change(path, body):
    if set(body) == {"export"} and body["export"] is True:
        return export(path)
    if set(body) != {"doc", "note", "highlight", "goal"}:
        raise ValueError("Revise sua anotação.")
    return save(path, **body)


def open_gtk(window):
    """Open an educational notebook on demand, including on keyboard-only displays."""
    import sqlite3
    from gi.repository import Gtk, Gdk, Pango

    try:
        data = read(window.database)
    except (ValueError, sqlite3.Error):
        window.status.set_text("Não foi possível abrir as anotações.")
        return
    if not data["items"]:
        window.status.set_text("Instale fichas para usar o caderno.")
        return

    dialog = Gtk.Dialog(title="Meu caderno", transient_for=window, modal=True, destroy_with_parent=True)
    dialog.set_default_size(min(640, window.get_size()[0]-30), min(560, window.get_size()[1]-70))
    content = dialog.get_content_area()
    scroll = Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    content.pack_start(scroll, True, True, 0)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin=12, spacing=7)
    scroll.add(box)
    box.add(Gtk.Label(label="Meu caderno   ·   Anote só material de estudo, sem dados de pacientes.",
                      wrap=True, max_width_chars=54, xalign=0))
    selector = Gtk.ComboBoxText()
    selector.get_accessible().set_name("Ficha")
    for item in data["items"]:
        selector.append(item["id"], item["title"])
    for cell in selector.get_cells():
        cell.set_property("ellipsize", Pango.EllipsizeMode.END)
        cell.set_property("max-width-chars", 40)
    box.add(selector)
    highlight = Gtk.Entry(placeholder_text="Destaque manual · até 240 caracteres")
    highlight.get_accessible().set_name("Destaque")
    box.add(highlight)
    box.add(Gtk.Label(label="Anotações · até 1.500 caracteres", xalign=0))
    note = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, accepts_tab=False, left_margin=6, right_margin=6,
                        top_margin=5, bottom_margin=5)
    note.get_accessible().set_name("Anotações")
    note.set_size_request(-1, 72)
    box.add(note)
    row = Gtk.Box(spacing=12)
    row.add(Gtk.Label(label="Meta diária de revisões"))
    goal = Gtk.SpinButton.new_with_range(1, 100, 1)
    goal.get_accessible().set_name("Meta diária")
    row.add(goal)
    box.add(row)
    box.add(Gtk.Label(label="Últimos sete dias · revisões por dia", xalign=0))
    bars = []
    for day in data["week"]:
        progress = Gtk.ProgressBar(show_text=True)
        progress.set_text(f'{day["day"]}   ·   {day["count"]}')
        bars.append(progress)
        box.add(progress)
    message = Gtk.Label(xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, max_width_chars=48,
                        margin_start=12, margin_end=12, margin_top=4, margin_bottom=4, selectable=True)
    content.pack_start(message, False, False, 0)
    dialog.add_button("Fechar", Gtk.ResponseType.CLOSE)
    dialog.add_button("Exportar TXT", 1)
    dialog.add_button("Salvar", Gtk.ResponseType.ACCEPT)
    current = None

    def refresh(*_):
        for day, bar in zip(data["week"], bars):
            bar.set_fraction(min(1, day["count"] / max(1, goal.get_value_as_int())))

    def values():
        goal.update()
        buf = note.get_buffer()
        return buf.get_text(*buf.get_bounds(), True), highlight.get_text(), goal.get_value_as_int()

    def dirty():
        return current is not None and values() != (current["note"], current["highlight"], data["goal"])

    def store():
        text, excerpt, target = values()
        try:
            save(window.database, current["id"], text, excerpt, target)
        except (ValueError, sqlite3.Error, OSError) as exc:
            message.set_text(str(exc))
            return False
        current.update(note=text, highlight=excerpt)
        data["goal"] = target
        message.set_text("Anotações e meta salvas neste aparelho.")
        return True

    def protect():
        if not dirty():
            return True
        ask = Gtk.MessageDialog(transient_for=dialog, modal=True, destroy_with_parent=True,
                                text="Salvar as alterações no caderno?")
        ask.add_button("Cancelar", Gtk.ResponseType.CANCEL)
        ask.add_button("Descartar", Gtk.ResponseType.REJECT)
        ask.add_button("Salvar", Gtk.ResponseType.ACCEPT)
        ask.set_default_response(Gtk.ResponseType.CANCEL)
        answer = ask.run()
        ask.destroy()
        return answer == Gtk.ResponseType.REJECT or (answer == Gtk.ResponseType.ACCEPT and store())

    def select(*_):
        nonlocal current
        if current and current["id"] == selector.get_active_id():
            return
        if not protect():
            selector.set_active_id(current["id"])
            return
        current = data["items"][selector.get_active()]
        highlight.set_text(current["highlight"])
        note.get_buffer().set_text(current["note"])
        goal.set_value(data["goal"])
        refresh()
        message.set_text("Ctrl+S salva a ficha e a meta. A exportação inclui os dados salvos.")
        scroll.get_vadjustment().set_value(0)

    def keys(_, event):
        if event.state & Gdk.ModifierType.CONTROL_MASK and event.keyval in (Gdk.KEY_s, Gdk.KEY_S):
            store()
            return True
        return False

    dialog.connect("key-press-event", keys)
    goal.connect("value-changed", refresh)
    selector.connect("changed", select)
    selector.set_active(0)
    dialog.show_all()
    selector.grab_focus()
    try:
        while True:
            response = dialog.run()
            if response == Gtk.ResponseType.ACCEPT:
                store()
            elif response == 1:
                if dirty():
                    message.set_text("Salve as alterações antes de exportar.")
                    continue
                try:
                    message.set_text("Caderno exportado em " + export(window.database)["file"])
                except (ValueError, OSError, sqlite3.Error):
                    message.set_text("Não foi possível exportar o caderno.")
            elif protect():
                break
    finally:
        dialog.destroy()
