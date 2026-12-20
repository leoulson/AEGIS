import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent/"files"))
import watch
import bootlog

with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, HOME=tmp):
    path = Path(tmp)
    bootlog.save(path, ["READY"])
    assert "READY" in (path/"AEGIS.TXT").read_text()
    with patch.object(watch, "record") as record:
        assert watch.supervise("auto", ["sh","-c",'echo READY > "$AEGIS_STAGE"; sleep .6'], 2) == 0
        assert watch.supervise("auto", ["sh","-c",'echo X11 > "$AEGIS_STAGE"; sleep 30'], .5) == 1
        record.assert_called_with("TIMEOUT")
        assert watch.supervise("native", ["false"], 2) == 1
        record.assert_called_with("FAIL")
    print("Supervisão · abertura, timeout, saída inesperada e registro OK")
