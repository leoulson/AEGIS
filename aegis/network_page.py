"""Native settings for NetworkManager, wired interfaces and Blueman.

The settings host owns navigation, focus and the worker queue. Only build()
and completion callbacks touch GTK. Device I/O is always submitted via run().
"""
from pathlib import Path
import re

SECURITY = {"wpa-psk": "WPA2 Pessoal", "sae": "WPA3 Pessoal", "open": "Aberta",
            "enterprise": "Empresarial", "unsupported": "Segurança incompatível"}
PERSONAL = ("wpa-psk", "sae", "open")
WIRED = {"connected": "Conectado", "disconnected": "Desconectado",
         "unavailable": "Sem sinal do cabo", "unmanaged": "Fora do NetworkManager"}


def ethernet(run):
    """Return only Linux interface names and link states, never IPs or profiles."""
    text = run("nmcli", "-t", "-f", "DEVICE,TYPE,STATE", "device", "status")
    if text is None:
        return None
    result = {}
    for line in text.splitlines():
        fields = line.split(":", 2)
        if (len(fields) == 3 and fields[1] == "ethernet"
                and re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,14}", fields[0])):
            result[fields[0]] = fields[2]
    return result


def change_ethernet(run, name, previous):
    # Hotplug or a spontaneous reconnection can invalidate a confirmation.
    devices = ethernet(run) or {}
    if previous not in ("connected", "disconnected") or devices.get(name) != previous:
        return {"error": "O estado do cabo mudou. Atualize a lista."}
    operation = "disconnect" if previous == "connected" else "connect"
    result = run("nmcli", "--wait", "3", "device", operation, name)
    if result is None:
        return {"error": "O Linux ainda não confirmou a mudança. Verifique o cabo e atualize a lista."}
    return {"message": "Desconexão solicitada." if operation == "disconnect" else "Conexão solicitada."}


def bluetooth(run):
    status = run("bluetoothctl", "show") or ""
    power = re.search(r"Powered:\s+(yes|no)\b", status)
    return (power[1] == "yes" if power else None,
            Path("/usr/bin/blueman-manager").is_file())


def _complete(host, result):
    if "error" in result:
        host.feedback(result["error"])
        return
    host.refresh()
    host.feedback(result.get("message", "Configuração atualizada."))


def _send(host, **body):
    def work():
        try:
            return host.wifi.request(body)
        finally:
            # Do not retain the password in callbacks or in the widget tree.
            body.pop("password", None)
    host.run(work, lambda result: _complete(host, result))


def _join(host, device, network=None):
    from gi.repository import Gtk, Pango
    hidden = network is None
    dialog = Gtk.Dialog(title="Conectar ao Wi-Fi", transient_for=host.window, modal=True,
                        destroy_with_parent=True, resizable=False)
    dialog.set_position(Gtk.WindowPosition.CENTER_ON_PARENT)
    dialog.add_button("Cancelar", Gtk.ResponseType.CANCEL)
    join = dialog.add_button("Conectar", Gtk.ResponseType.OK)
    box = dialog.get_content_area()
    box.set_spacing(8)
    box.set_margin_start(16)
    box.set_margin_end(16)
    box.set_margin_bottom(10)
    box.set_margin_top(12)

    def line(text):
        item = Gtk.Label(label=text, xalign=0, wrap=True, max_width_chars=35,
                         wrap_mode=Pango.WrapMode.WORD_CHAR)
        box.add(item)
        return item

    if hidden:
        line("Nome da rede oculta")
        name = Gtk.Entry(max_length=32)
        name.get_accessible().set_name("Nome da rede")
        box.add(name)
        security = Gtk.ComboBoxText()
        security.get_accessible().set_name("Segurança")
        for key in PERSONAL:
            security.append(key, SECURITY[key])
        security.set_active(0)
        box.add(security)
    else:
        line(network["name"])
        line(SECURITY[network["mode"]])

    password = Gtk.Entry(visibility=False, max_length=64, placeholder_text="Senha",
                         input_purpose=Gtk.InputPurpose.PASSWORD)
    password.get_accessible().set_name("Senha da rede")
    box.add(password)
    save = Gtk.CheckButton(label="Salvar no Linux e reconectar")
    box.add(save)
    warning = line("Esta rede é aberta. A conexão será temporária.")

    def mode():
        return security.get_active_id() if hidden else network["mode"]

    def changed(*_):
        secure = mode() != "open"
        password.set_text("")
        password.set_visible(secure)
        save.set_active(False)
        save.set_visible(secure)
        warning.set_visible(not secure)
        join.set_label("Conectar" if secure else "Conectar sem senha")

    if hidden:
        security.connect("changed", changed)
    password.connect("activate", lambda *_: dialog.response(Gtk.ResponseType.OK))
    dialog.show_all()
    changed()
    (name if hidden else password if mode() != "open" else join).grab_focus()
    try:
        if dialog.run() != Gtk.ResponseType.OK:
            return
        body = dict(action="connect", device=device, hidden=hidden, mode=mode(),
                    name=name.get_text() if hidden else network["name"],
                    password=password.get_text() if mode() != "open" else "",
                    remember=save.get_active() and mode() != "open")
    finally:
        password.set_text("")
        dialog.destroy()
    _send(host, **body)


def _wired(host, ports):
    host.heading("Ethernet")
    if ports is None:
        host.note("Não foi possível consultar o NetworkManager.")
    elif not ports:
        host.note("Nenhuma porta de rede detectada.")
    for name, state in (ports or {}).items():
        button = None
        if state in ("connected", "disconnected"):
            title = "Desconectar" if state == "connected" else "Conectar"

            def change(interface=name, old=state, verb=title):
                host.confirm(f"{verb} o cabo de rede em {interface}?", lambda: host.run(
                    lambda: change_ethernet(host.controls.run, interface, old),
                    lambda result: _complete(host, result)))

            button = host.button(title, change)
        host.row(name, button, WIRED.get(state, "Verifique o estado no Linux"))


def _wireless(host, info):
    host.heading("Wi-Fi")
    if "error" in info:
        host.note(info["error"])
        return
    device = host._wifi_device = info["device"]
    if len(info["devices"]) > 1:
        from gi.repository import Gtk
        choice = Gtk.ComboBoxText()
        for interface in info["devices"]:
            choice.append(interface, interface)
        choice.set_active_id(device)

        def switch(combo):
            host._wifi_device = combo.get_active_id()
            host.refresh()

        choice.connect("changed", switch)
        host.row("Adaptador", choice)
    if not info["hardware"]:
        host.note("Wi-Fi bloqueado pelo dispositivo. Confira o adaptador e a região no Linux.")
    else:
        on = info["enabled"]
        verb = "Desativar" if on else "Ativar"

        def radio():
            host.confirm(f"{verb} o Wi-Fi em todos os adaptadores?", lambda: _send(
                host, action="radio", device=device, enabled=not on, confirm=True))

        host.row(device, host.button(verb, radio), "Wi-Fi ligado" if on else "Wi-Fi desligado")
        if not info["managed"]:
            host.note("O NetworkManager não gerencia este adaptador.")

    ready = info["enabled"] and info["hardware"] and info["managed"]
    if ready:
        if info["active"] != "/":
            def disconnect():
                host.confirm("Desconectar do Wi-Fi? O perfil salvo será mantido.", lambda: _send(
                    host, action="disconnect", device=device, active=info["active"], confirm=True))
            active = next((ap["name"] for ap in info["networks"] if ap["active"]), "Wi-Fi")
            host.row(active, host.button("Desconectar", disconnect),
                     "Conectado" if info["connected"] else "Conectando…")
        host.row("Redes próximas", host.button("Buscar redes", lambda: _send(
            host, action="scan", device=device)))
        for ap in info["networks"]:
            if ap["active"]:
                continue
            detail = f'{ap["signal"]}% · {SECURITY[ap["mode"]]}'
            button = None
            if ap["mode"] in PERSONAL:
                button = host.button("Conectar", lambda item=ap: _join(host, device, item))
            else:
                detail += " · Use um perfil do Linux"
            host.row(ap["name"], button, detail)
        if not info["networks"]:
            host.note("Nenhuma rede visível. Tente uma nova busca.")
        host.row("Rede oculta", host.button("Adicionar", lambda: _join(host, device)))
    if info["saved"]:
        host.heading("Redes salvas")
        for saved in info["saved"]:
            def forget(uuid=saved["uuid"]):
                host.confirm("Excluir este perfil do Linux? A rede pode ser desconectada para todos "
                             "os usuários do perfil.", lambda: _send(
                                 host, action="forget", device=device, uuid=uuid, confirm=True))

            remove = host.button("Esquecer", forget)
            actions = remove
            if ready and saved["available"] and not saved["active"]:
                from gi.repository import Gtk
                actions = Gtk.Box(spacing=6)
                actions.add(host.button("Usar", lambda uuid=saved["uuid"]: _send(
                    host, action="saved", device=device, uuid=uuid)))
                actions.add(remove)
            status = "Em uso" if saved["active"] else (
                "Reconexão automática" if saved["automatic"] else "Conexão manual")
            host.row(saved["label"], actions, status)


def _bluetooth(host, state):
    enabled, manager = state
    host.heading("Bluetooth")
    if enabled is None:
        host.note("Bluetooth indisponível. Confira o adaptador USB e o serviço Bluetooth no Linux.")
        return

    def change(action, value):
        def done(result):
            if "error" in result:
                host.feedback(result["error"])
            elif action == "pair":
                host.feedback("Selecione o dispositivo no Blueman e confirme o código de pareamento.")
            else:
                _complete(host, result)

        host.run(lambda: host.controls.request(dict(action=action, value=value, confirm=True)), done)

    verb = "Desativar" if enabled else "Ativar"
    question = ("Desativar o Bluetooth? Teclados e outros dispositivos serão desconectados."
                if enabled else "Ativar o Bluetooth?")
    host.row("Adaptador", host.button(verb, lambda: host.confirm(
        question, lambda: change("bluetooth", not enabled))), "Ligado" if enabled else "Desligado")
    if enabled and manager:
        host.row("Dispositivos", host.button("Parear", lambda: change("pair", True)),
                 "Abrir o gerenciador Blueman")
    elif enabled:
        host.note("O pareamento requer o gerenciador Blueman.")


def build(host, section):
    """Populate the active 'network' or 'bluetooth' section on demand."""
    if section == "bluetooth":
        host.run(lambda: bluetooth(host.controls.run), lambda state: _bluetooth(host, state))
    else:
        device = getattr(host, "_wifi_device", "")

        def render(result):
            ports, info = result
            _wired(host, ports)
            _wireless(host, info)

        host.run(lambda: (ethernet(host.controls.run),
                          host.wifi.request(dict(action="status", device=device))), render)
