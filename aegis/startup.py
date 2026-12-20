"""Startup markers. No document, query, user identifiers or patient data."""
import os
from pathlib import Path
import platform


def view():
    selected = os.environ.get("AEGIS_VIEW", "")
    if selected in ("", "auto", "webkit") and platform.machine().startswith("armv6"):
        return "native"
    return "webkit" if selected == "auto" else selected


def mark(stage):
    file = os.getenv("AEGIS_STAGE")
    if file:
        try:
            target = Path(file)
            temp = target.with_suffix(".tmp")
            temp.write_text(stage, encoding="ascii")
            temp.replace(target)
        except OSError:
            pass
