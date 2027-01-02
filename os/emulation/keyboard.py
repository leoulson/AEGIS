"""Observe the installed GTK client. Drive only XTEST in the disposable guest."""
import ctypes as C
import os
from pathlib import Path
import runpy
import sys
import time

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk, Gdk


class Keyboard:
    """Separate X connection. The X server dispatches every press to the focused window."""

    def __init__(self):
        x11 = C.CDLL("libX11.so.6")
        self.open = x11.XOpenDisplay
        self.open.argtypes = [C.c_char_p]
        self.open.restype = C.c_void_p
        self.code = x11.XKeysymToKeycode
        self.code.argtypes = [C.c_void_p, C.c_ulong]
        self.code.restype = C.c_ubyte
        self.flush = x11.XFlush
        self.flush.argtypes = [C.c_void_p]
        self.fake = C.CDLL("libXtst.so.6").XTestFakeKeyEvent
        self.fake.argtypes = [C.c_void_p, C.c_uint, C.c_int, C.c_ulong]
        self.display = self.open(None)
        if not self.display:
            raise RuntimeError("Cannot open test connection to Xorg")

    def send(self, name):
        code = self.code(self.display, Gdk.keyval_from_name(name))
        if not code or not all(self.fake(self.display, code, down, 0) for down in (1, 0)):
            raise RuntimeError("Cannot send " + name)
        self.flush(self.display)


def capture(window, folder, stem):
    # Require a rendered and nonuniform GDK frame before sending a key.
    w, h = window.get_size()
    image = Gdk.pixbuf_get_from_window(window.get_window(), 0, 0, w, h)
    if image is None or w < 640 or h < 400:
        raise RuntimeError("Unexpected GTK size")
    data = image.get_pixels()
    if len(set(data[::257])) < 8:
        raise RuntimeError("Blank GTK capture")
    image.savev(str(folder / (stem + ".png")), "png", [], [])


def wait_for(predicate, error):
    """Yield to GTK until the previous key takes effect, even on a slow guest."""
    deadline = time.monotonic() + 10
    while not predicate():
        if time.monotonic() >= deadline:
            raise RuntimeError(error)
        yield 200


def exercise(window, folder, stage, log):
    keys = Keyboard()
    capture(window, folder, "panel")
    log("FRAME")
    # Hold for a second, independent capture via the QEMU monitor.
    yield 10000
    keys.send("Return")
    yield from wait_for(lambda: window.confirm_button is None and stage.read_text() == "READY",
                        "Enter did not acknowledge the visible dashboard")
    log("ENTER READY")
    keys.send("F6")
    yield from wait_for(lambda: window.areas.get_visible_child_name() == "workbench",
                        "F6 did not open the study tools")
    exam = window.areas.get_visible_child()
    if exam.section != "exams":
        raise RuntimeError("Expected exam settings")
    for _ in range(20):
        if window.get_focus() == exam.begin:
            break
        focus = window.get_focus()
        keys.send("Tab")
        yield from wait_for(lambda: window.get_focus() != focus, "Tab did not advance focus")
    else:
        raise RuntimeError("Start button unavailable from keyboard")
    keys.send("Return")
    yield from wait_for(lambda: exam.timer is not None, "Exam did not start")
    if len(exam.questions) != 5 or exam.index != 0:
        raise RuntimeError("Expected five questions")
    # Allow the first question to paint before collecting screenshots.
    yield 1000
    capture(window, folder, "exam")
    log("EXAM")
    yield 10000
    for index in range(5):
        if exam.index != index:
            raise RuntimeError("Exam navigation failed")
        keys.send("a")
        yield from wait_for(lambda: exam.answers[index] == 0, "Answer key was not received")
        keys.send("Return")
        yield from wait_for(lambda: exam.index != index or exam.timer is None,
                            "Enter did not advance or finish the exam")
    if exam.timer is not None or exam.grade["total"] != 5 or not all(
            item["selected"] == 0 and len(item["reasons"]) == 3 for item in exam.grade["items"]):
        raise RuntimeError("Expected five graded answers with explanations")
    log("EXAM GRADED 5")
    keys.send("Escape")
    yield from wait_for(lambda: window.areas.get_visible_child_name() == "library",
                        "Esc did not close the exam")
    keys.send("F7")
    yield from wait_for(lambda: window.areas.get_visible_child_name() == "workbench",
                        "F7 did not open the study tools")
    tools = window.areas.get_visible_child()
    if tools.section != "clinical" or len(tools.tools) != 18:
        raise RuntimeError("F7 did not open the eighteen calculators")
    keys.send("Escape")
    yield from wait_for(lambda: window.areas.get_visible_child_name() == "library",
                        "Esc did not return to the library")
    log("KEYBOARD PASS")


def main():
    app = Path(sys.argv[1]).resolve()
    folder = Path.home() / ".cache/aegis-lab"
    folder.mkdir(parents=True, exist_ok=True)
    stage = Path(os.environ["AEGIS_STAGE"])
    (folder / "monitor").write_text(f"{stage}\n{os.getpid()}\n")
    events = folder / "events"
    events.write_text("")
    sequence = None

    def log(message):
        with events.open("a") as stream:
            stream.write(message + "\n")

    def tick():
        nonlocal sequence
        try:
            if sequence is None:
                for window in Gtk.Window.list_toplevels():
                    if (window.get_mapped() and getattr(window, "is_modern", False)
                            and window.confirm_button is not None and stage.exists()
                            and stage.read_text() == "PAINT"):
                        sequence = exercise(window, folder, stage, log)
                        break
                else:
                    return True
            GLib.timeout_add(next(sequence), tick)
        except StopIteration:
            pass
        except Exception as exc:
            log(f"KEYBOARD FAIL {type(exc).__name__} {str(exc)[:160]}")
        return False

    GLib.timeout_add(500, tick)
    sys.argv = sys.argv[1:]
    sys.path.insert(0, str(app.parent))
    runpy.run_path(str(app), run_name="__main__")


if __name__ == "__main__":
    main()
