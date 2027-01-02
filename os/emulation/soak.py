"""Exercise the running, offline GTK client and SQLite every minute for four hours."""
from pathlib import Path
import sys
from time import monotonic, sleep


def exercise(db, pulse, pid, seconds=14400, pause=60):
    from aegis import library, learning
    started = monotonic()
    marker = None
    samples = 0
    while True:
        current = pulse.stat().st_mtime_ns
        if current == marker or pulse.with_name("stage").read_text().strip() != "READY":
            raise RuntimeError("GTK stopped responding")
        marker = current
        rows = library.search(db, "bronquiolite apneia")
        if not rows or rows[0]["id"] != "pediatria.bronquiolite":
            raise RuntimeError("Search failed")
        if not learning.summary(db)["totals"]["sessions"]:
            raise RuntimeError("Session lost")
        rss = next(line.split()[1] for line in Path(f"/proc/{pid}/status").read_text().splitlines()
                   if line.startswith("VmRSS:"))
        samples += 1
        elapsed = monotonic() - started
        print(f"AEGIS-SOAK sample={samples} seconds={elapsed:.1f} rss_kib={rss}", flush=True)
        if elapsed >= seconds:
            if samples < seconds // (pause * 2) or library.inspect_db(db) != 153:
                raise RuntimeError("Incomplete endurance test")
            print(f"AEGIS-SOAK PASS {seconds}", flush=True)
            return
        sleep(pause)


if __name__ == "__main__":
    sys.path.insert(0, str(Path.home() / ".local/share/aegis-prototipo"))
    from aegis import library
    stage, pid = (Path.home() / ".cache/aegis-lab/monitor").read_text().splitlines()
    exercise(library.DB_DEFAULT, Path(stage).with_name("pulse"), int(pid))
