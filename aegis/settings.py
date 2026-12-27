"""Native device preferences. The library remains usable without desktop services."""
from datetime import datetime
import os
from pathlib import Path
import platform
import shutil
from threading import Thread

from gi.repository import GLib, Gtk, Pango
from . import __version__, control, device, panel, readiness, study, wifi
from .dashboard import VERT, action, label, pack, scroller, styled

SECTIONS = {"appearance": "Aparência", "network": "Rede", "bluetooth": "Bluetooth",
            "display": "Tela", "sound": "Som", "keyboard": "Teclado",
            "clock": "Data e hora", "storage": "Armazenamento", "system": "Sistema",
            "power": "Energia"}


def text(value, style=None):
    item = label(value, style)
    item.set_line_wrap(True)
    item.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    item.set_width_chars(5)
    item.set_max_width_chars(58)
    return item


def select(items, current):
    field = Gtk.ComboBoxText()
    for key, value in items.items():
        field.append(str(key), value)
    field.set_active_id(str(current))
    return field


def disk_label(size):
    return (f"{size / 1024**3:.1f} GB" if size >= 1024**3 else
            f"{size / 1024**2:.1f} MB").replace(".", ",")


def machine():
    model = readiness.read("/proc/device-tree/model")
    temp = readiness.read("/sys/class/thermal/thermal_zone0/temp")
    memory = {}
    for line in readiness.read("/proc/meminfo").splitlines():
        key, _, value = line.partition(":")
        if key in ("MemTotal", "MemAvailable") and value.split() and value.split()[0].isdigit():
            memory[key] = int(value.split()[0]) // 1024
    info = [("Dispositivo", model or platform.system()), ("Arquitetura", platform.machine())]
    if temp.isdigit():
        info.append(("Temperatura", f"{int(temp)/1000:.1f} °C".replace(".", ",")))
    if "MemTotal" in memory and "MemAvailable" in memory:
        info.append(("Memória disponível", f'{memory["MemAvailable"]} de {memory["MemTotal"]} MiB'))
    process = readiness.process_memory()
    for key, title in (("rss_mib", "RAM do aplicativo"), ("pico_mib", "Pico nesta sessão")):
        if key in process:
            info.append((title, f"{process[key]} MiB".replace(".", ",")))
    return info


class Settings(Gtk.Box):
    def __init__(self, window):
        super().__init__(name="settings")
        self.window = window
        self.db = window.database
        self.controls = control.Controls(self.db)
        self.wifi = wifi.Wifi()
        self.power = device.Power(window.updater)
        self.busy = False
        self.disposed = False
        self.connect("destroy", self._dispose)
        self.section = None
        self.buttons = {}
        self.side = pack(self, Gtk.Box(orientation=VERT, name="sidebar"))
        self.side.set_size_request(172, -1)
        from .visual import brand
        logo = pack(self.side, brand(110))
        logo.set_halign(Gtk.Align.START)
        logo.set_margin_start(16)
        logo.set_margin_top(9)
        back = pack(self.side, self.button("‹  Voltar", window.close_settings))
        back.set_margin_top(8)
        back.set_margin_bottom(6)
        menu = Gtk.Box(orientation=VERT, spacing=2, margin_start=7, margin_end=7)
        pack(self.side, scroller(menu), True)
        for name, caption in SECTIONS.items():
            entry = action(caption, lambda s=name: self.open(s), label(caption, trim=True))
            self.buttons[name] = pack(menu, entry)
        main = pack(self, Gtk.Box(orientation=VERT), True)
        top = pack(main, Gtk.Box(spacing=8, margin=14))
        self.title = pack(top, label("", "page-title", True), True)
        self.reload = pack(top, self.button("Recarregar", self.refresh))
        self.body = Gtk.Box(orientation=VERT, margin_start=16, margin_end=16, margin_bottom=16)
        self.scroll = pack(main, scroller(self.body), True)
        self.box = self.body
        self.notice = pack(main, text("", "notice"))
        self.notice.set_no_show_all(True)

    def _dispose(self, *_):
        self.disposed = True

    @staticmethod
    def button(title, callback):
        return action(title, callback)

    def heading(self, title):
        widget = pack(self.box, label(title, "group-title", True))
        widget.set_margin_top(10)
        widget.set_margin_bottom(6)

    def note(self, message):
        hint = pack(self.box, text(message, "hint"))
        hint.set_margin_top(7)
        hint.set_margin_bottom(8)

    def row(self, title, widget=None, detail=""):
        row = pack(self.box, styled(Gtk.Box(spacing=10), "setting-row"))
        left = pack(row, Gtk.Box(orientation=VERT, spacing=2, valign=Gtk.Align.CENTER), True)
        if title:
            pack(left, text(title))
        if detail:
            pack(left, text(detail, "hint"))
        if widget is not None:
            widget.set_valign(Gtk.Align.CENTER)
            if isinstance(widget, (Gtk.ComboBox, Gtk.Entry, Gtk.Scale)):
                widget.get_accessible().set_name(title)
            pack(row, widget)
        return row

    def feedback(self, message):
        self.notice.set_text(message)
        self.notice.set_visible(bool(message))

    def confirm(self, question, callback):
        dialog = Gtk.MessageDialog(transient_for=self.window, modal=True, destroy_with_parent=True,
                                   text=question, message_type=Gtk.MessageType.QUESTION)
        dialog.add_button("Cancelar", Gtk.ResponseType.CANCEL)
        dialog.add_button("Confirmar", Gtk.ResponseType.ACCEPT)
        dialog.set_default_response(Gtk.ResponseType.CANCEL)
        try:
            yes = dialog.run() == Gtk.ResponseType.ACCEPT
        finally:
            dialog.destroy()
        if yes and not self.disposed:
            callback()

    def _sensitive(self, active):
        self.busy = not active
        for part in (self.side, self.body, self.reload):
            part.set_sensitive(active)

    def run(self, work, done):
        """Serialize actions. Only GTK's thread reads or modifies widgets."""
        if self.busy or self.disposed:
            return
        self._sensitive(False)
        self.feedback("Aguarde…")

        def finish(ok, value):
            if self.disposed:
                return False
            self._sensitive(True)
            if self.notice.get_text() == "Aguarde…":
                self.feedback("")
            if ok:
                done(value)
                self.body.show_all()
                if not self.busy and not self.window.get_focus():
                    self.buttons[self.section].grab_focus()
            else:
                self.feedback("Não foi possível concluir a operação. Confira o dispositivo e as permissões.")
            return False

        def task():
            try:
                result = work()
            except Exception:
                # Do not copy subprocess details, network names or credentials to boot logs.
                GLib.idle_add(finish, False, None)
            else:
                GLib.idle_add(finish, True, result)

        try:
            Thread(target=task, name="aegis-setting", daemon=True).start()
        except RuntimeError:
            finish(False, None)

    def open(self, section):
        if self.busy:
            return
        self.section = section
        self.title.set_text(SECTIONS[section])
        for name, entry in self.buttons.items():
            ctx = entry.get_style_context()
            (ctx.add_class if name == section else ctx.remove_class)("active")
        self.refresh()
        self.buttons[section].grab_focus()

    def refresh(self):
        if self.busy:
            return
        for child in self.box.get_children():
            child.destroy()
        self.feedback("")
        if self.section in ("network", "bluetooth"):
            from . import network_page
            network_page.build(self, self.section)
        elif self.section in ("display", "sound"):
            from . import hardware_page
            hardware_page.build(self, self.section)
        else:
            getattr(self, "build_" + self.section)()
        self.box.show_all()
        self.scroll.get_vadjustment().set_value(0)

    def build_appearance(self):
        prefs = self.window.theme
        self.heading("Interface")
        theme = select({"light": "Claro", "dark": "Escuro"}, prefs["theme"])
        self.row("Tema", theme)
        contrast = Gtk.CheckButton(label="Ativar")
        contrast.set_active(prefs.get("contrast", False))
        self.row("Alto contraste", contrast)
        scale = select({i: f"{i}%" for i in (100, 110, 120)}, prefs.get("scale", 100))
        self.row("Tamanho dos menus", scale)
        self.heading("Leitura")
        font = select({i: f"{i} px" for i in range(14, 23)}, prefs["font"])
        self.row("Tamanho do texto", font, "Também ajustável com Ctrl e + ou −")
        sample = pack(self.box, styled(text("O exame começa pela história clínica."), "sample"))
        def preview(*_):
            sample.set_markup('<span font_family="serif" size="' + str(int(font.get_active_id())*768)
                              + '">O exame começa pela história clínica.</span>')
        font.connect("changed", preview)
        preview()

        def apply():
            prefs.update(theme=theme.get_active_id(), font=int(font.get_active_id()),
                         contrast=contrast.get_active(), scale=int(scale.get_active_id()))
            self.window.apply_style()
            self.window.refresh_icons()
            if panel.save_settings(**prefs):
                self.feedback("Aparência salva.")
            else:
                self.feedback("Aparência aplicada somente nesta sessão.")

        self.apply_appearance = styled(self.button("Aplicar", apply), "primary")
        self.row("", self.apply_appearance)

    def setting(self, name, value, question):
        def completed(result):
            if "error" in result:
                self.feedback(result["error"])
            else:
                self.refresh()
                self.feedback("Alteração aplicada.")
        self.confirm(question, lambda: self.run(
            lambda: self.controls.request(dict(action=name, value=value, confirm=True)), completed))

    def build_keyboard(self):
        self.heading("Idioma do teclado")
        languages = dict(br="Português · Brasil", us="Inglês · EUA", pt="Português · Portugal", es="Espanhol")
        field = select(languages, self.controls.settings()["layout"])
        self.row("Layout", field)
        self.row("Teste o teclado", Gtk.Entry(width_chars=12, max_length=60, placeholder_text="ç  á  ?"))
        self.row("", self.button("Aplicar teclado", lambda: self.setting(
            "layout", field.get_active_id(), "Alterar o teclado desta sessão gráfica?")))
        self.heading("Atalhos")
        for key, title in [("Ctrl+K", "Pesquisar"), ("F9", "Mostrar ou ocultar o menu"), ("F2", "Calculadora"),
                           ("Alt+S", "Configurações"), ("Alt+U", "Atualizações"), ("F10", "Sair do aplicativo")]:
            self.row(title, label(key, "hint"))

    def build_clock(self):
        def read():
            def get(key):
                return (self.controls.run("timedatectl", "show", "-p", key, "--value") or "").strip()
            return get("Timezone"), get("NTP")
        def render(result):
            zone, ntp = result
            self.heading("Horário local")
            self.row("Agora", label(datetime.now().strftime("%d/%m/%Y    %H:%M")))
            if not zone:
                self.note("O serviço de hora do Linux está indisponível.")
                return
            zones = {z: z.split("/")[-1].replace("_", " ") for z in control.ZONES}
            if zone not in zones:
                self.note("Fuso atual do sistema — " + zone)
            field = select(zones, zone if zone in zones else "America/Sao_Paulo")
            self.row("Fuso horário", field)
            self.row("", self.button("Aplicar fuso", lambda: self.setting(
                "zone", field.get_active_id(), "Alterar o fuso horário do sistema?")))
            if ntp in ("yes", "no"):
                self.row("Sincronização automática", self.button("Desativar" if ntp == "yes" else "Ativar",
                         lambda: self.setting("ntp", ntp == "no", "Alterar a sincronização de hora?")))
            if ntp == "no":
                stamp = Gtk.Entry(width_chars=16, max_length=16)
                stamp.set_text(datetime.now().strftime("%Y-%m-%d %H:%M"))
                self.row("Ajuste manual", stamp, "AAAA-MM-DD HH:MM")
                def manual():
                    value = stamp.get_text().strip()
                    try:
                        datetime.strptime(value, "%Y-%m-%d %H:%M")
                    except ValueError:
                        self.feedback("Confira a data e a hora.")
                        return
                    self.setting("time", value.replace(" ", "T"), f"Ajustar a data e a hora para {value}?")
                self.row("", self.button("Ajustar hora", manual))
        self.run(read, render)

    def build_storage(self):
        from . import recovery
        def read():
            disk = shutil.disk_usage(self.db.parent)
            return disk, self.db.stat().st_size, recovery.backups(self.db)
        def render(info):
            disk, size, copies = info
            self.heading("Volume do acervo")
            bar = Gtk.ProgressBar()
            bar.set_fraction(disk.used / max(disk.total, 1))
            pack(self.box, bar)
            self.row("Disponível", label(disk_label(disk.free)), disk_label(disk.total) + " no total")
            self.row("Banco de estudos", label(disk_label(size)))
            self.row("Cópias locais", label(str(len(copies))))
            def backup():
                self.run(lambda: study.change(self.db, {"action": "backup"}), saved)
            def saved(result):
                self.refresh()
                self.feedback("Cópia salva em " + result["file"])
            self.row("Backup", self.button("Criar cópia", lambda: self.confirm(
                "Criar uma cópia do banco de estudos neste dispositivo?", backup)))
            self.note("Guarde uma cópia fora do cartão. Para restaurar no OS, saia com F10 e escolha 3, depois 1. No Linux, use --recovery.")
            if copies:
                self.heading("Cópias nesta pasta")
            def verify(name):
                def checked(result):
                    self.feedback(result["message"])
                self.run(lambda: recovery.inspect_backup(self.db, name), checked)
            for entry in copies[:10]:
                name = entry["name"]
                kind = "Automática" if entry["automatic"] else "Manual"
                row = self.row(kind + " · " + entry["date"],
                               self.button("Verificar", lambda n=name: verify(n)),
                               disk_label(entry["size"]) + " · " + name[:24] + "…")
                row.set_tooltip_text(name)
            if len(copies) > 10:
                self.note("Exibindo as 10 mais recentes. Use a opção 4 em --recovery para verificar as demais.")
        self.run(read, render)

    def build_system(self):
        self.heading("Sobre o AEGIS")
        self.row("Aplicativo", self.button("Atualizações", self.window.update), __version__)
        image = self.controls.settings()["image"]
        if image:
            self.row("AEGIS OS", label(image))
        for title, value in machine():
            self.row(title, None, value)
        self.note("Uso educacional. A revisão clínica do acervo está pendente.")

    def build_power(self):
        self.heading("Sessão")
        self.row("Fechar o AEGIS", self.button("Sair", self.window.close))
        self.heading("Dispositivo")
        for op, name in (("reboot", "Reiniciar"), ("poweroff", "Desligar")):
            self.row("", self.button(name, lambda a=op, t=name: self.energy(a, t)))
        self.note("Conclua ou cancele as atualizações antes de reiniciar ou desligar.")

    def energy(self, op, name):
        def offer(result):
            if "error" in result:
                self.feedback(result["error"])
                return
            def submit():
                response = self.power.request({"action": op, "token": result["token"]})
                if response.get("ok") and os.getenv("AEGIS_WATCH") == "1":
                    # A confirmed shutdown should not look like a video crash next boot.
                    (Path.home()/".local/state/aegis/video-pending").unlink(missing_ok=True)
                return response
            self.confirm(name + " o dispositivo agora?", lambda: self.run(submit, finish))
        def finish(result):
            if result.get("ok"):
                self.window.close()
            else:
                self.feedback(result["error"])
        self.run(lambda: self.power.request({"action": op}), offer)
