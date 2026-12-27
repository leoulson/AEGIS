"""Read-only rescue client for the prepared catalog, including a broken X server."""
import shutil
import sys
import time
import sqlite3
import textwrap
from contextlib import closing
from . import library, lookup


def benchmark(path=library.DB_DEFAULT):
    """Fixed, read-only workload, independent from the user's history."""
    start = time.monotonic()
    with closing(library.connect(path)) as db:
        rows = lookup.find(db, "bronquiolite apneia", 500)
    found = time.monotonic()
    if not rows:
        raise ValueError("Verifique a ficha de bronquiolite.")
    library.read(path, rows[0]["id"], view="text")
    end = time.monotonic()
    print(f"SQLite · busca {(found-start)*1000:.0f} ms · leitura {(end-found)*1000:.0f} ms (sem tela)")


def main(path=library.DB_DEFAULT):
    print("AEGIS · leitura offline · uso educacional")
    while True:
        term = input("Pesquisar (Enter lista tudo, /sair volta ao menu) > ").strip()
        if term == "/sair":
            return
        try:
            with closing(library.connect(path)) as db:
                rows = lookup.find(db, term, 500)
            if not rows:
                print("Nada encontrado.")
                continue
            width, height = shutil.get_terminal_size()
            size = max(3, height - 5)
            for start in range(0, len(rows), size):
                for index, row in enumerate(rows[start:start+size], start+1):
                    print(f"{index:3} {row['title'][:width-6]}")
                key = input("Número abre · Enter avança · q volta > ").strip()
                if key == "q":
                    break
                if key.isdecimal() and len(key) <= 4 and 1 <= int(key) <= len(rows):
                    doc = library.read(path, rows[int(key)-1]["id"], view="text")
                    lines = []
                    for part in (doc["title"] + "\n" + doc["body"]).splitlines():
                        lines.extend(textwrap.wrap("".join(c for c in part if c.isprintable()), max(20,width-2)) or [""])
                    for offset in range(0, len(lines), size):
                        print("\n".join(lines[offset:offset+size]))
                        if input("Enter avança · q volta > ") == "q":
                            break
                    break
        except (sqlite3.Error, ValueError, OSError) as exc:
            print("Confira o acervo pela opção 2.", exc)
            return


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["--benchmark"]:
            benchmark()
        else:
            main()
    except (OSError, sqlite3.Error, ValueError) as error:
        print("Não foi possível medir o acervo.", error)
    except (EOFError, KeyboardInterrupt):
        pass
