"""On-demand keyboard workspace for practice and clinical exercises."""
from datetime import datetime
import sqlite3
from time import monotonic

from gi.repository import Gtk, GLib, Pango

from .dashboard import VERT, action, label, pack, scroller, styled


def paragraph(text, style=None):
    widget = label(text, style)
    widget.set_line_wrap(True)
    widget.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    widget.set_max_width_chars(75)
    return widget


def picker(name, choices):
    widget = Gtk.ComboBoxText()
    widget.get_accessible().set_name(name)
    for value, title in choices:
        widget.append(value, title)
    widget.set_active(0)
    return widget


def duration(seconds):
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


class Workbench(Gtk.Box):
    def __init__(self, window, section):
        super().__init__(orientation=VERT, spacing=8, margin=12)
        self.window, self.section = window, section
        self.timer = None
        self.connect("destroy", self.stop)
        bar = pack(self, Gtk.Box(spacing=12))
        self.back = pack(bar, action("Voltar · Esc", self.leave))
        self.heading = pack(bar, label("", "heading", True), True)
        self.elapsed = pack(bar, label("", "heavy"))
        self.body = Gtk.Box(orientation=VERT, spacing=10, margin=5)
        self.scroll = pack(self, scroller(self.body), True)
        self.footer = pack(self, Gtk.Box(spacing=10))

    def open(self):
        if self.section == "learning":
            self.report()
        elif self.section == "clinical":
            self.calculators()
        else:
            self.setup()

    def stop(self, *_):
        if self.timer is not None:
            GLib.source_remove(self.timer)
            self.timer = None

    def leave(self):
        if self.timer is not None:
            box = Gtk.MessageDialog(transient_for=self.window, modal=True,
                                    text="Sair do simulado sem corrigir as respostas?")
            box.add_button("Continuar", Gtk.ResponseType.CANCEL)
            box.add_button("Descartar", Gtk.ResponseType.OK)
            box.set_default_response(Gtk.ResponseType.CANCEL)
            response = box.run()
            box.destroy()
            if response != Gtk.ResponseType.OK:
                return
        self.window.close_workbench()

    def reset(self, heading):
        self.heading.set_text(heading)
        for box in self.body, self.footer:
            for child in box.get_children():
                child.destroy()
        self.scroll.get_vadjustment().set_value(0)

    def show_page(self, focus):
        self.show_all()
        focus.grab_focus()

    def key(self, key):
        if key == "Escape":
            self.leave()
        elif key in ("Page_Up", "Page_Down"):
            adj = self.scroll.get_vadjustment()
            step = adj.get_page_increment()
            adj.set_value(adj.get_value() + (step if key == "Page_Down" else -step))
        elif self.timer is not None and key.lower() in ("a", "b", "c"):
            self.select("abc".index(key.lower()))
        elif (self.timer is not None and key in ("Return", "KP_Enter")
              and self.answers[self.index] is not None
              and self.window.get_focus() == self.options[self.answers[self.index]]):
            self.next.clicked()
        elif self.timer is not None and key in ("Right", "Left"):
            self.move(1 if key == "Right" else -1)
        else:
            return False
        return True

    def calculators(self):
        from . import clinical
        self.reset("Ferramentas clínicas")
        self.tools = clinical.tools()
        self.picker = pack(self.body, picker("Ferramenta", [(t["id"], t["title"]) for t in self.tools]))
        self.form = pack(self.body, Gtk.Box(orientation=VERT, spacing=8))
        self.result = pack(self.footer, paragraph("", "heavy"), True)
        pack(self.footer, action("Limpar", self.render))
        self.submit = pack(self.footer, styled(action("Calcular", self.calculate), "primary"))
        self.picker.connect("changed", self.render)
        self.render()
        self.show_page(self.picker)

    def render(self, *_):
        for child in self.form.get_children():
            child.destroy()
        tool = self.tools[self.picker.get_active()]
        self.fields = {}
        self.result.set_text("")
        pack(self.form, paragraph(tool["population"], "heavy"))
        pack(self.form, paragraph(tool["limits"], "hint"))
        grid = pack(self.form, Gtk.Grid(column_spacing=15, row_spacing=6))
        for row, field in enumerate(tool["fields"]):
            title = field["label"]
            if "options" in field:
                widget = picker(title, [("", "Selecione…"), *field["options"]])
            else:
                widget = Gtk.Entry(max_length=24, width_chars=12)
                widget.get_accessible().set_name(title)
                widget.connect("activate", self.calculate)
            widget.connect("changed", lambda *_: self.result.set_text(""))
            widget.set_hexpand(True)
            self.fields[field["id"]] = widget
            grid.attach(paragraph(title), 0, row, 1, 1)
            grid.attach(widget, 1, row, 1, 1)
        pack(self.form, paragraph(tool["formula"], "notice"))
        pack(self.form, paragraph(f'{tool["source"]} · Consulta em {tool["date"]}\n{tool["url"]}', "hint"))
        self.form.show_all()
        self.scroll.get_vadjustment().set_value(0)

    def calculate(self, *_):
        from . import clinical
        values = {key: w.get_text() if isinstance(w, Gtk.Entry) else w.get_active_id()
                  for key, w in self.fields.items()}
        try:
            result = clinical.calculate(self.picker.get_active_id(), values)
        except ValueError as exc:
            result = str(exc)
        self.result.set_text(result)

    def report(self, period=7):
        from . import learning
        self.reset("Desempenho")
        try:
            data = learning.summary(self.window.database)
        except (ValueError, OSError, sqlite3.Error):
            pack(self.body, paragraph("Não foi possível consultar o desempenho."))
            self.show_page(self.back)
            return
        totals = data["totals"]
        pack(self.body, paragraph(f'{totals["sessions"]} simulados   ·   {totals["correct"]}/{totals["attempts"]} acertos'
                                   f'   ·   {duration(totals["seconds"])} em simulados desde a 0.4.9'))
        pack(self.body, paragraph(f'Leitura estimada · {duration(totals["reading"])}   ·   '
                                   f'Total · {duration(totals["reading"] + totals["seconds"])}'))
        pack(self.body, paragraph("Últimos 7 dias", "heading"))
        pack(self.body, paragraph(data["weekly"]["text"]))
        pack(self.body, paragraph("Plano de hoje e avisos", "heading"))
        remaining = max(0, data["goal"] - data["series"][-1]["reviews"])
        progress = "Meta de hoje atingida."
        if remaining:
            amount = "Falta 1 revisão" if remaining == 1 else f"Faltam {remaining} revisões"
            progress = amount + " para a meta de hoje."
        pack(self.body, paragraph(f'{progress}   ·   Caderno de erros · {data["errors"]}'))
        if self.window.updater and getattr(self.window.updater, "pending", None):
            pack(self.body, paragraph("Atualização disponível. Volte e use Alt+U para conferir."))
        pack(self.body, paragraph(f'{data["plan"]["due"]} cartões para rever agora. '
                                  'A prioridade estima o risco de esquecimento pelo atraso e pelos erros.', "hint"))
        for reading in data["plan"]["readings"]:
            caption = reading["reason"] + "  ·  " + reading["title"]
            entry = pack(self.body, action(caption, lambda item=reading: self.read_plan(item),
                                           label(caption, trim=True)))
            entry.set_tooltip_text(caption)
        pack(self.body, paragraph("Revisões agendadas · atrasadas incluídas hoje", "heading"))
        calendar = pack(self.body, Gtk.Box(spacing=3, homogeneous=True))
        for day in data["calendar"]:
            caption = datetime.fromisoformat(day["day"]).strftime("%d/%m")
            pack(calendar, label(f'{caption}\n{day["cards"]}', "heavy"), True)
        row = pack(self.body, Gtk.Box(spacing=8))
        pack(row, paragraph("Atividade", "heading"), True)
        for n in (7, 30):
            choice = pack(row, action(f"{n} dias", lambda size=n: self.report(size)))
            if n == period:
                styled(choice, "primary")
        series = data["series"][-period:]
        pack(self.body, paragraph(f'{sum(d["reviews"] for d in series)} revisões   ·   '
                                   f'{sum(d["attempts"] for d in series)} questões   ·   barras por meta diária'))
        for day in reversed(series):
            stamp = datetime.fromisoformat(day["day"]).strftime("%d/%m")
            bar = pack(self.body, Gtk.ProgressBar(show_text=True))
            bar.set_fraction(min(1, day["reviews"] / data["goal"]))
            bar.set_text(f'{stamp}   ·   {day["reviews"]}/{data["goal"]} revisões   ·   '
                         f'{day["correct"]}/{day["attempts"]} acertos')
        pack(self.body, paragraph("Acertos por especialidade · menor aproveitamento primeiro", "heading"))
        if not data["areas"]:
            pack(self.body, paragraph("Conclua um simulado para iniciar a análise."))
        for item in data["areas"]:
            pack(self.body, paragraph(f'{item["area"]}   ·   {item["correct"]}/{item["attempts"]}  ({item["accuracy"]}%)'))
        self.notice = pack(self.body, paragraph(""))
        self.notice.set_selectable(True)
        train = pack(self.footer, action("Treinar pontos fracos", self.training))
        train.set_sensitive(any(r["correct"] < r["attempts"] for r in data["areas"]))
        pack(self.footer, action("Meu caderno", self.notebook))
        pack(self.footer, action("Exportar CSV", self.csv))
        self.show_page(self.back)

    def read_plan(self, item):
        window = self.window
        self.leave()
        window.show_home()
        window.return_home = True
        window.open_item(item)

    def training(self):
        self.setup()
        self.area.set_active_id("@focus")
        self.begin.grab_focus()

    def csv(self):
        from . import learning
        try:
            self.notice.set_text("Exportado em " + learning.export(self.window.database)["file"])
        except (OSError, ValueError, sqlite3.Error):
            self.notice.set_text("Não foi possível exportar. Confira o espaço disponível.")
        self.notice.grab_focus()

    def notebook(self):
        from . import notebook
        notebook.open_gtk(self.window)

    def setup(self):
        from . import practice
        self.reset("Simulados")
        self.elapsed.set_text("")
        try:
            data = practice.overview(self.window.database)
        except (sqlite3.Error, ValueError):
            pack(self.body, paragraph("Não foi possível consultar os simulados."))
            self.show_page(self.back)
            return
        pack(self.body, paragraph(f'{data["total"]} questões · Erros e respostas em branco entram na revisão.'))
        areas = [("", "Todas as especialidades")]
        areas.extend((a["category"], f'{a["category"]} · {a["total"]}') for a in data["areas"])
        areas.append(("@focus", "Treinar até três áreas de menor aproveitamento"))
        self.area = pack(self.body, picker("Especialidade", areas))
        for cell in self.area.get_cells():
            cell.set_property("ellipsize", Pango.EllipsizeMode.END)
            cell.set_property("max-width-chars", 34)
        self.limit = pack(self.body, picker("Tamanho do simulado", [(str(n), f"Até {n} questões")
                                                                    for n in (5, 10, 20, 50, 100, 200)]))
        self.errors = pack(self.body, Gtk.CheckButton(label=f'Só o caderno de erros ({len(data["errors"])})'))
        self.errors.set_sensitive(bool(data["errors"]))
        pack(self.footer, action("Meu caderno", self.notebook))
        self.feedback = pack(self.footer, paragraph(""), True)
        self.begin = pack(self.footer, styled(action("Começar", self.start), "primary"))
        pack(self.body, paragraph("Histórico de simulados", "heading"))
        if not data["history"]:
            pack(self.body, paragraph("Os resultados aparecerão aqui ao concluir o primeiro simulado.", "hint"))
        for attempt in data["history"]:
            when = datetime.fromisoformat(attempt["finished"]).strftime("%d/%m/%Y %H:%M")
            pack(self.body, paragraph(f'{when}  ·  {attempt["category"]}  ·  '
                                      f'{attempt["score"]}/{attempt["total"]}  ·  {duration(attempt["seconds"])}'))
        if data["errors"]:
            pack(self.body, paragraph("Caderno de erros", "heading"))
            for item in data["errors"]:
                pack(self.body, paragraph(f'{item["category"]} · {item["title"]}'))
        self.show_page(self.area)

    def start(self):
        from . import practice
        try:
            area = self.area.get_active_id()
            exam = practice.start(self.window.database, "" if area == "@focus" else area,
                                  int(self.limit.get_active_id()), self.errors.get_active(), area == "@focus")
        except (sqlite3.Error, ValueError) as exc:
            self.feedback.set_text(str(exc))
            return
        self.session = exam["session"]
        self.questions = exam["questions"]
        self.answers = [None] * len(self.questions)
        self.index = 0
        self.started = monotonic()
        self.tick()
        self.timer = GLib.timeout_add_seconds(1, self.tick)
        self.question()

    def tick(self):
        self.elapsed.set_text(duration(int(monotonic() - self.started)))
        return True

    def select(self, index):
        self.answers[self.index] = index
        for i, button in enumerate(self.options):
            ctx = button.get_style_context()
            (ctx.add_class if i == index else ctx.remove_class)("primary")
        self.options[index].grab_focus()
        hint = "corrigir" if self.index == len(self.questions) - 1 else "avançar"
        self.feedback.set_text(f'Marcada · {"ABC"[index]}   ·   Enter para {hint}')

    def move(self, delta):
        if 0 <= self.index + delta < len(self.questions):
            self.index += delta
            self.question()

    def question(self):
        item = self.questions[self.index]
        self.reset(f"Questão {self.index + 1} de {len(self.questions)}")
        pack(self.body, paragraph(item["question"], "heavy"))
        self.options = []
        for i, choice in enumerate(item["options"]):
            text = "ABC"[i] + "  ·  " + choice
            self.options.append(pack(self.body, action(text, lambda n=i: self.select(n), paragraph(text))))
        self.feedback = pack(self.footer, paragraph("A, B ou C para responder", "hint"), True)
        prev = pack(self.footer, action("← Anterior", lambda: self.move(-1)))
        prev.set_sensitive(self.index > 0)
        if self.index == len(self.questions) - 1:
            self.next = pack(self.footer, styled(action("Corrigir", self.finish), "primary"))
        else:
            self.next = pack(self.footer, action("Próxima →", lambda: self.move(1)))
        selected = self.answers[self.index]
        self.show_page(self.options[selected or 0])
        if selected is not None:
            self.select(selected)

    def finish(self):
        from . import practice
        seconds = int(monotonic() - self.started)
        try:
            self.grade = practice.finish(self.window.database, self.session, self.answers, seconds)
        except (sqlite3.Error, ValueError) as exc:
            self.feedback.set_text(str(exc))
            return
        self.stop()
        self.elapsed.set_text(duration(seconds))
        self.correction(0)

    def correction(self, index):
        grade = self.grade
        item = grade["items"][index]
        self.reset(f'{grade["score"]} de {grade["total"]} acertos   ·   Correção {index+1}/{grade["total"]}')
        pack(self.body, paragraph(item["title"], "heading"))
        pack(self.body, paragraph(item["question"]))
        if item["selected"] is None:
            pack(self.body, paragraph("Em branco", "hint"))
        for i, (text, reason) in enumerate(zip(item["options"], item["reasons"])):
            tag = " · correta" if item["answer"] == i else ""
            if i == item["selected"]:
                tag += " · sua resposta"
            pack(self.body, paragraph("ABC"[i] + tag + "   " + text, "heavy"))
            pack(self.body, paragraph(reason))
        pack(self.body, paragraph(item["explanation"], "notice"))
        pack(self.footer, action("Simulados", self.setup))
        prev = pack(self.footer, action("← Anterior", lambda: self.correction(index - 1)))
        prev.set_sensitive(index > 0)
        following = pack(self.footer, action("Próxima →", lambda: self.correction(index + 1)))
        following.set_sensitive(index + 1 < grade["total"])
        self.show_page(self.scroll)
