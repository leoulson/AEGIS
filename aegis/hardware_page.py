"""GTK controls. All hardware access and subprocess waits run outside the UI."""
import math
import time

from gi.repository import GLib, Gtk, Pango
from . import hardware, control


def choose(options, current):
    field = Gtk.ComboBoxText()
    for key, caption in options.items():
        field.append(key, caption)
    field.set_active_id(current)
    field.set_sensitive(len(options) > 1)
    for renderer in field.get_cells():
        if isinstance(renderer, Gtk.CellRendererText):
            renderer.set_property("ellipsize", Pango.EllipsizeMode.END)
            renderer.set_property("max-width-chars", 18)
    return field


def percentage(host, name, action, value, minimum):
    scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, minimum, 100, 1)
    scale.set_size_request(142, -1)
    scale.set_digits(0)
    scale.set_value(value)
    scale.connect("format-value", lambda _, n: f"{n:.0f}%")
    scale.get_accessible().set_name(name)
    host.row(name, scale)

    def apply():
        level = int(scale.get_value())
        body = dict(action=action, value=level, confirm=True)

        def applied(result):
            if result.get("error"):
                host.feedback(result["error"])
                return
            host.feedback("Ajuste aplicado.")

        host.confirm(f"Alterar {name.lower()} para {level}%?",
                     lambda: host.run(lambda: host.controls.request(body), applied))

    host.row("", host.button("Aplicar " + name.lower(), apply))


def trial_result(host, code):
    messages = {
        0: "Ajuste mantido nesta sessão.",
        1: "O modo anterior foi restaurado.",
        2: "Não foi possível testar o modo. Confira o monitor conectado."
    }
    host.refresh()
    host.feedback(messages.get(code, "Não foi possível confirmar a restauração. Saia com F10 e reabra o AEGIS."))


def verify_video(host, result):
    proc, deadline = result
    if proc is None:
        trial_result(host, deadline)
        return
    dialog = Gtk.MessageDialog(transient_for=host.window, modal=True, destroy_with_parent=True,
                               text="Manter esta imagem?")
    dialog.add_button("Restaurar", Gtk.ResponseType.CANCEL)
    dialog.add_button("Manter", Gtk.ResponseType.ACCEPT)
    dialog.set_default_response(Gtk.ResponseType.CANCEL)

    def tick():
        left = math.ceil(deadline - time.monotonic())
        if left <= 0 or proc.poll() is not None:
            dialog.response(Gtk.ResponseType.CANCEL)
        else:
            dialog.format_secondary_text(f"A tela volta ao modo anterior em {left} s.")
        return True

    tick()
    timer = GLib.timeout_add(250, tick)
    try:
        keep = dialog.run() == Gtk.ResponseType.ACCEPT and time.monotonic() < deadline
    finally:
        GLib.source_remove(timer)
        dialog.destroy()
    host.run(lambda: hardware.finish_trial(proc, keep), lambda code: trial_result(host, code))


def display(host, values):
    info, brightness = values
    host.heading("Monitor")
    if not info:
        screen = host.window.get_screen()
        host.row("Área de trabalho", Gtk.Label(label=f"{screen.get_width()} × {screen.get_height()}"))
        host.note("Ajustes de vídeo exigem um monitor ativo em uma sessão X11 compatível.")
    else:
        out, mode, direction, rate = info["current"]
        sizes = choose({m: m.replace("x", " × ") for m in info["modes"]}, mode)
        turns = choose({d: hardware.ROTATIONS[d] for d in info["rotations"]}, direction)
        host.row("Resolução", sizes, f"{out} · {rate.replace('.', ',')} Hz")
        host.row("Orientação", turns)

        def preview():
            size, turn = sizes.get_active_id(), turns.get_active_id()
            if not hardware.fits(size, turn):
                host.feedback("A tela precisa ter pelo menos 640 × 480 após a rotação. Escolha uma resolução maior.")
                return
            if (size, turn) == (mode, direction):
                host.feedback("A tela já usa estes ajustes.")
                return
            host.confirm("Testar esta imagem? Sem confirmação em 15 segundos, o sistema tenta restaurar a anterior.",
                         lambda: host.run(lambda: hardware.start_trial(info["current"], size, turn),
                                          lambda result: verify_video(host, result)))

        if sizes.get_sensitive() or turns.get_sensitive():
            host.row("", host.button("Testar imagem", preview))
            host.note("As alterações valem até encerrar a sessão gráfica.")
    if brightness is None:
        host.note("Se o monitor tiver botões de brilho, use-os para ajustar a iluminação.")
    else:
        percentage(host, "Brilho", "brightness", brightness, 5)


def sound(host, values):
    (mixer, volume), (backend, outputs, selected) = values
    host.heading("Reprodução")
    if outputs:
        field = choose(outputs, selected)
        field.set_tooltip_text(outputs[selected])
        field.connect("changed", lambda w: w.set_tooltip_text(w.get_active_text()))
        host.row("Saída de áudio", field)
        if len(outputs) > 1:
            def switch():
                choice = field.get_active_id()
                if choice == selected:
                    host.feedback("Esta saída já está em uso.")
                    return

                def done(ok):
                    host.refresh()
                    host.feedback("Saída alterada." if ok else "O Linux não confirmou a troca da saída.")

                host.confirm("Alterar a saída de áudio padrão?",
                             lambda: host.run(lambda: hardware.select_output(backend, choice), done))

            host.row("", host.button("Usar esta saída", switch))
    else:
        host.note("O Linux não oferece seleção de saída neste dispositivo.")
    if volume is not None:
        percentage(host, "Volume", "volume", volume, 0)
        host.note(f"Controle de volume do ALSA · {mixer}")
    else:
        host.note("Nenhum controle de volume compatível foi encontrado.")


def build(host, section):
    if section == "display":
        def probe():
            data = host.controls.run("brightnessctl", "-c", "backlight", "-m", "info")
            return hardware.video(), control.percentage(data)

        host.run(probe, lambda values: display(host, values))
    elif section == "sound":
        host.run(lambda: (host.controls.audio(), hardware.outputs()),
                 lambda values: sound(host, values))
