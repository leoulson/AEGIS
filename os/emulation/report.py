"""Summarize measured virtual events only. Missing events stay missing."""
import json
from pathlib import Path
import re
import sys


def result(folder, mode):
    if mode not in ("standard", "full", "power", "soak"):
        raise ValueError("Unknown lab mode")
    text = (folder / "serial.log").read_text(errors="replace")
    restart = folder / "recovery.log"
    after = restart.read_text(errors="replace") if restart.exists() else ""
    stages = {}
    for seconds, name, available in re.findall(
            r"([0-9]+[.][0-9]+)s +([A-Z0-9]+) +[^\r\n]*? +(-?\d+) MiB disponiveis", text):
        stages[name] = dict(s=float(seconds), available_mib=int(available))
    sql = {k: float(v) for k, v in re.findall(r"sqlite_(search_ms|read_ms)=([0-9]+[.][0-9]+)", text)}
    panel = folder / "panel.png"
    exam = folder / "exam.png"
    failures = {"UNSEEN", "FAIL", "TIMEOUT", "STALL", "STARTERR", "RESCUE", "NOACK", "TEXTERR"}
    limits = re.findall(r"guest_limit=(256|512)", (folder / "qemu.txt").read_text())
    memory = int(limits[0]) if len(limits) == 1 else 0
    observed = re.search(r"guest_MemTotal_KiB=(\d+)", text)
    checks = {
        "memory_limit": bool(memory and observed and (memory - 120)*1024 < int(observed[1]) <= memory*1024),
        "offline": "AEGIS-PROBE PASS" in text,
        "PAINT": "PAINT" in stages,
        "READY": ("PAINT" in stages and "READY" in stages and
                  0 < stages["PAINT"]["s"] <= stages["READY"]["s"]),
        "session": not failures.intersection(stages),
        "panel": panel.is_file() and panel.stat().st_size > 0,
        "exam": (exam.is_file() and exam.stat().st_size > 0 and panel.is_file()
                 and exam.read_bytes() != panel.read_bytes() and "EXAM GRADED 5" in text),
        "keyboard": "KEYBOARD PASS" in text,
        "sqlite_timings": set(sql) == {"read_ms", "search_ms"},
        "sqlite_recovery": "sqlite_interruption=OK" in text,
        "end": "AEGIS-LAB FINISHED" in text if mode != "power" else "AEGIS-LAB CUT" in text,
    }
    if mode == "soak":
        checks["four_hours"] = "AEGIS-SOAK PASS 14400" in text
    if mode == "full":
        checks["signed_upgrade_rollback"] = "AEGIS-LAB UPGRADE PASS" in text
    if mode == "power":
        checks["after_cut"] = ("AEGIS-PROBE POWER-CYCLE PASS" in after and
                               "AEGIS-LAB RECOVERED" in after and " RESCUE " in after
                               and " TEXTERR " not in after)
    return dict(memory_mib=memory, image=(folder / "image.txt").read_text().strip(), mode=mode,
                environment="QEMU ARMv6", stages=stages, sqlite=sql,
                checks=checks, success=all(checks.values()))


def summary(data):
    rows = ["### AEGIS OS · ARMv6 virtual", "",
            "Medições do convidado QEMU. A memória disponível é a do sistema inteiro. "
            "O tempo do SQLite exclui a renderização. Não extrapole para o B+ físico.", "",
            "| Ensaio | Resultado |", "|---|---|"]
    rows += [f'| {key} | {"OK" if status else "Sem confirmação"} |' for key, status in data["checks"].items()]
    rows.extend(["", "| Evento | Segundos desde o boot | MiB disponíveis |", "|---|---:|---:|"])
    rows += [f'| {name} | {stage["s"]} | {stage["available_mib"]} |' for name,stage in data["stages"].items()]
    if data["sqlite"]:
        rows += ["", "SQLite · " + " · ".join(f"{key} = {value}" for key, value in data["sqlite"].items())]
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    path = Path(sys.argv[1])
    data = result(path, sys.argv[2])
    (path / "report.json").write_text(json.dumps(data, indent=2) + "\n")
    (path / "report.md").write_text(summary(data))
