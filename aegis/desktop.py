"""GTK 3 window for a single private AEGIS session. Optional outside the OS image."""
import sys
from urllib.parse import urlsplit


def session_url(url):
    parts = urlsplit(url)
    return (parts.scheme == "http" and parts.hostname == "127.0.0.1"
            and parts.username is None and parts.port and parts.path.endswith("/index.html"))


def main(url, mode):
    if not session_url(url) or mode not in ("kiosk", "window"):
        return 2
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("WebKit2", "4.1")
    from gi.repository import GLib, Gtk, WebKit2

    window = Gtk.Window(title="AEGIS")
    window.set_default_size(960, 640)
    context = WebKit2.WebContext.new_ephemeral()
    context.set_sandbox_enabled(True)
    view = WebKit2.WebView.new_with_context(context)
    settings = view.get_settings()
    settings.set_enable_developer_extras(False)
    settings.set_hardware_acceleration_policy(WebKit2.HardwareAccelerationPolicy.NEVER)
    view.set_zoom_level(1)
    failed = [False]
    loaded = [False]

    def error(*args):
        failed[0] = True
        window.destroy()
        return True

    def policy(widget, decision, kind):
        if kind == WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION:
            decision.ignore()
            return True
        if kind == WebKit2.PolicyDecisionType.NAVIGATION_ACTION:
            uri = decision.get_navigation_action().get_request().get_uri()
            if uri.split("#", 1)[0] != url:
                decision.ignore()
                return True
        return False

    def changed(widget, event):
        if event == WebKit2.LoadEvent.FINISHED:
            loaded[0] = True
            if __package__:
                from .startup import mark
            else:
                from startup import mark
            mark("READY")

    def timeout():
        if not loaded[0]:
            error()
        return False

    window.connect("destroy", lambda *_: Gtk.main_quit())
    view.connect("web-process-terminated", error)
    view.connect("load-failed", error)
    view.connect("load-changed", changed)
    view.connect("decide-policy", policy)
    view.connect("close", lambda *_: window.destroy())
    view.connect("context-menu", lambda *_: True)
    window.add(view)
    if mode == "kiosk":
        window.fullscreen()
    window.show_all()
    GLib.timeout_add_seconds(80, timeout)
    view.load_uri(url)
    Gtk.main()
    return int(failed[0])


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
