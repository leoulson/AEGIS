"""Summarize this workflow's independent cold starts without hiding missing runs."""
import json
from pathlib import Path
from statistics import median
import sys

from report import result


def main(root, sha):
    ready = []
    print("## Partidas do AEGIS OS em QEMU ARMv6\n")
    print("Cada ensaio inicia outra cópia da mesma imagem. Tempos do convidado virtual.")
    print("\n| Partida | Resultado | PAINT (s) | READY (s) |")
    print("|---:|---|---:|---:|")
    for index in range(1, 11):
        suffix = "" if index == 1 else "-" + str(index)
        mode = {1: "full", 10: "power"}.get(index, "standard")
        path = root / ("AEGIS-OS-0.4.9-serial" + suffix) / "report.json"
        try:
            data = json.loads(path.read_text())
            paint = float(data["stages"]["PAINT"]["s"])
            seconds = float(data["stages"]["READY"]["s"])
            if (data["image"] != "0.4.9 " + sha or data["mode"] != mode or data["success"] is not True
                    or not 0 < paint <= seconds < 10000 or data != result(path.parent, mode)):
                raise ValueError("Unconfirmed boot")
        except (OSError, KeyError, TypeError, ValueError):
            print(f"| {index} | Sem confirmação | — | — |")
            continue
        ready.append(seconds)
        print(f"| {index} | OK | {paint:.1f} | {seconds:.1f} |")
    print(f"\n**{len(ready)}/10 partidas confirmadas.**")
    if len(ready) != 10:
        return 1
    print(f"Mediana até READY no emulador de {median(ready):.1f} s. "
          "O ensaio de recuperação após corte da VM é uma partida adicional.")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), sys.argv[2]))
