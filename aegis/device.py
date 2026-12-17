"""Explicitly confirmed power controls for the desktop session."""
from pathlib import Path
from secrets import token_urlsafe, compare_digest
import subprocess
from time import monotonic


class Power:
    def __init__(self, updater, run=subprocess.run):
        self.updater = updater
        self.run = run
        self.intent = None

    def request(self, body):
        action = body.get("action")
        if action not in ("poweroff", "reboot") or set(body) not in ({"action"}, {"action", "token"}):
            raise ValueError("Operação inválida.")
        # Keep the updater idle between the last check and the systemd request.
        with self.updater.lock:
            if self.updater.pending or self.updater.busy:
                self.intent = None
                return {"error": "Conclua ou cancele a atualização antes de usar os controles de energia."}
            if self.updater.stopping:
                return {"error": "Solicitação já enviada ao Linux."}
            if "token" not in body:
                token = token_urlsafe(24)
                self.intent = (action, token, monotonic() + 30)
                return {"token": token}
            intent, self.intent = self.intent, None
            if (not intent or action != intent[0] or monotonic() >= intent[2]
                    or not isinstance(body["token"], str) or not body["token"].isascii()
                    or not compare_digest(body["token"], intent[1])):
                return {"error": "Confirmação inválida ou expirada. Tente novamente."}
            binary = next((p for p in ("/usr/bin/systemctl", "/bin/systemctl") if Path(p).is_file()), None)
            if not binary:
                return {"error": "Este Linux não oferece systemctl."}
            try:
                self.run([binary, "--no-ask-password", "--no-block", action],
                         check=True, timeout=5, capture_output=True)
            except (OSError, subprocess.SubprocessError):
                return {"error": "O Linux não confirmou a operação. Verifique as permissões da sessão."}
            self.updater.stopping = True
            return {"ok": True}
