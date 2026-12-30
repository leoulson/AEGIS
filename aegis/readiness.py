"""Offline inventory and review worksheet. No patient, study or wireless profile data."""
import csv
import io
from pathlib import Path
import re
import struct

from . import __version__, integrity, library, updates, wifi


def read(path):
    try:
        return Path(path).read_text().strip("\x00\n ")
    except (OSError, UnicodeError):
        return ""


def process_memory():
    """Linux reports resident memory and the high-water mark of this process in KiB."""
    status = read("/proc/self/status")
    result = {}
    for key, name in (("VmRSS", "rss_mib"), ("VmHWM", "pico_mib")):
        row = re.search(rf"^{key}:[ \t]+([0-9]{{1,12}})[ \t]+kB$", status, re.MULTILINE)
        if row:
            result[name] = round(int(row[1]) / 1024, 1)
    return result


def micro_sd_at_boot(path=Path("/run/aegis-log/AEGIS.TXT")):
    """Use only the OS logger's two numerical fields. Never forward raw logs."""
    try:
        with path.open("rb") as source:
            header = source.readline(1024).strip().rsplit(b" | ", 1)[-1]
    except OSError:
        header = b""
    found = re.fullmatch(rb"microSD mmcblk0, (?:([0-9]{1,12}) MiB|capacidade indisponivel), "
                         rb"RO=([01?]) \(nao mede saude fisica\)", header)
    if not found:
        return {"estado": "Sem dados do microSD na inicialização"}
    return {"estado": "SD detectado em mmcblk0. A saúde física não foi testada.",
            "capacidade_mib": int(found[1]) if found[1] else None,
            "bloco_somente_leitura": {b"0": False, b"1": True}.get(found[2])}


def hardware():
    model = read("/proc/device-tree/model") or "Modelo indisponível"
    devices = list(Path("/sys/class/net").glob("*/wireless"))
    leds = sorted(Path("/sys/class/leds").glob("*"))
    # Firmware may spell B+ as "B Plus" and omit the generation number.
    target = re.fullmatch(r"Raspberry Pi (?:1 )?Model B(?:\+| Plus)(?: Rev [\d.]+)?", model)
    return dict(processo=process_memory(), modelo=model, pi1_b_plus=target is not None,
                bits_python=struct.calcsize("P") * 8, interfaces_wifi=len(devices),
                leds=[{"nome": led.name, "gatilho": next(
                    (t[1:-1] for t in read(led / "trigger").split() if t.startswith("[")), None)}
                      for led in leds],
                assinatura_obrigatoria=updates.requires_signature())


def local_links(net=Path("/sys/class/net")):
    """Read carrier state only. An active link does not establish internet access."""
    result = {"internet": "Não testada"}
    links = {"ethernet": [], "wifi": []}
    try:
        for device in net.iterdir():
            if (device / "wireless").is_dir() or (device / "phy80211").exists():
                kind = "wifi"
            elif (device / "device").exists() and read(device / "type") == "1":
                kind = "ethernet"
            else:
                continue  # Ignore loopback, bridges, tunnels and non-Ethernet devices.
            state = read(device / "carrier")
            if state not in ("0", "1"):
                state = {"up": "1", "down": "0"}.get(read(device / "operstate"))
            links[kind].append(state)
    except OSError:
        return dict(result, ethernet="Indisponível", wifi="Indisponível")
    for kind, states in links.items():
        result[kind] = ("Não detectado" if not states else "Conectado" if "1" in states
                        else "Indisponível" if None in states else "Sem conexão")
    return result


def survey():
    report = hardware()
    report["microsd_no_boot"] = micro_sd_at_boot()
    report["rede_local"] = local_links()
    try:
        bus = wifi.Bus()
        devices = list(wifi.adapters(bus))
        report.update(networkmanager=bus.get(wifi.BASE, wifi.NM, "Version"),
                      wifi_gerenciado=any(d["Managed"] for _, d in devices),
                      radio_wifi=bus.get(wifi.BASE, wifi.NM, "WirelessEnabled"))
    except (wifi.Problem, OSError, ValueError, KeyError, RuntimeError) as exc:
        report["networkmanager"] = str(exc) if isinstance(exc, wifi.Problem) else "Indisponível"
    return report


def review_csv():
    stream = io.StringIO()
    writer = csv.writer(stream, delimiter=";")
    writer.writerow(["AEGIS", "Especialidade", "Pacote", "Versão do pacote", "Ficha", "Título",
                     "Seção", "Tópico", "Texto para conferir", "Fontes", "Situação atual",
                     "Revisor", "Data da revisão", "Parecer", "Correção proposta"])
    for pack in integrity.load_all(library.BUNDLED).values():
        for card in pack["cards"]:
            sources = {s["id"]: s["citation"] + " | " + s["url"] + " | " + s["accessed"]
                       for s in card["sources"]}
            for section in card["sections"]:
                row = [__version__, card["category"], pack["package"], pack["version"],
                       card["id"], card["title"], section["id"], section["title"], section["body"],
                       "\n".join(sources[key] for key in section["sources"]), card["status"], "", "", "", ""]
                writer.writerow(["'" + str(s) if str(s).lstrip().startswith(("=", "+", "-", "@"))
                                 else s for s in row])
    return stream.getvalue()


def export_review(target):
    data = review_csv()
    with Path(target).open("x", encoding="utf-8-sig", newline="") as output:
        output.write(data)
