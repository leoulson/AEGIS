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


def hardware():
    model = read("/proc/device-tree/model") or "Modelo indisponível"
    devices = list(Path("/sys/class/net").glob("*/wireless"))
    leds = sorted(Path("/sys/class/leds").glob("*"))
    # Firmware may spell B+ as "B Plus" and omit the generation number.
    target = re.fullmatch(r"Raspberry Pi (?:1 )?Model B(?:\+| Plus)(?: Rev [\d.]+)?", model)
    return dict(modelo=model, pi1_b_plus=target is not None,
                bits_python=struct.calcsize("P") * 8, interfaces_wifi=len(devices),
                leds=[{"nome": led.name, "gatilho": next(
                    (t[1:-1] for t in read(led / "trigger").split() if t.startswith("[")), None)}
                      for led in leds],
                assinatura_obrigatoria=updates.requires_signature())


def survey():
    report = hardware()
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
