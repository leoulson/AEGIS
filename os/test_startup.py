"""Hardware-independent simulations of the application's supervisor and exporter."""
from io import BytesIO
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import call, patch
sys.path.insert(0, str(Path(__file__).parent/"files"))
import watch
import bootlog

with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, HOME=tmp, XDG_RUNTIME_DIR=tmp):
    root = Path(tmp)
    state, run, fat = root/"state", root/"run", root/"boot"
    for folder in state, run, fat:
        folder.mkdir()
    with patch.object(bootlog.time, "sleep"):
        bootlog.events(BytesIO(b"SAFE\nX11\nAPP\nVERIFY\nGTK\n"), run, state, fat)
        assert b"GTK" in (state/"AEGIS.TXT").read_bytes()
        assert not list(fat.iterdir())
        bootlog.events(BytesIO(b"CLASSIC\nuser query\nPAINT\nUNSEEN\n"), run, state, fat)
        assert not list(fat.iterdir())
        previous = (state/"AEGIS.TXT").read_bytes()
        assert b"GTK" in (state/"ANTERIOR.TXT").read_bytes()
        assert b"0.4.4" in previous and b"CLASSIC" in previous
        assert b"UNSEEN" in previous and b"user query" not in previous
        with patch.object(Path, "is_mount", return_value=True):
            bootlog.events(BytesIO(b"SAFE\nREADY\nSTALL\nEXPORT\n"), run, state, fat)
        assert (fat/"ANTERIOR.TXT").read_bytes() == previous
        assert b"STALL" in (fat/"AEGIS.TXT").read_bytes()
        assert (run/"result").read_bytes().startswith(b"OK ")
        old = (fat/"AEGIS.TXT").read_bytes()
        with patch.object(Path, "is_mount", return_value=False):
            bootlog.events(BytesIO(b"EXPORT\nTEXT\n"), run, state, fat)
        assert (run/"result").read_bytes().startswith(b"ERROR ")
        assert (fat/"AEGIS.TXT").read_bytes() == old
        assert b"TEXT" in (state/"AEGIS.TXT").read_bytes()
        bootlog.events(BytesIO(b"X11\n" * 100), run, state, fat)
        assert len((state/"AEGIS.TXT").read_bytes().splitlines()) == 33
    print("Registro limitado, última etapa antes de PAINT, exportação e bootfs ausente OK")

    with patch.object(watch, "record") as record, patch.object(watch.platform, "machine", return_value="armv6l"):
        def launch(script, mode="auto", timeout=2):
            return watch.supervise(mode, ["sh", "-ec", script], timeout, confirmation=.6, stall=.7)

        pending = root/".local/state/aegis/video-pending"
        pending.parent.mkdir(parents=True)
        (pending.parent/"safe-ok").touch()
        classic = 'test "$AEGIS_SAFE:$AEGIS_CLASSIC:$AEGIS_CONFIRM" = 1:1:1; echo READY > "$AEGIS_STAGE"'
        assert launch(classic, "safe") == 0
        assert call("CLASSIC") in record.call_args_list
        assert not pending.exists()
        assert launch('test "$AEGIS_CONFIRM:$AEGIS_CLASSIC" = 1:0; echo X11 > "$AEGIS_STAGE"; exec sleep 30', timeout=.5) == 1
        record.assert_called_with("TIMEOUT")
        assert pending.exists()
        assert launch('echo PAINT > "$AEGIS_STAGE"; exec sleep 30') == 1
        record.assert_called_with("UNSEEN")
        assert launch('echo READY > "$AEGIS_STAGE"; exec sleep 30') == 1
        record.assert_called_with("STALL")
        # Installing after GTK stops can exceed the stall threshold. A true
        # installer hang is still bounded by the normal VERIFY deadline.
        install = '''echo READY > "$AEGIS_STAGE"
            sleep .4
            echo VERIFY > "$AEGIS_STAGE"
            sleep 1
        '''
        for followup in ('echo READY > "$AEGIS_STAGE"', '''echo APP > "$AEGIS_STAGE"
            sleep .3
            echo VERIFY > "$AEGIS_STAGE"
            sleep .3
            echo READY > "$AEGIS_STAGE"'''):
            record.reset_mock()
            assert launch(install + followup) == 0
            record.assert_has_calls([call("READY"), call("VERIFY")])
            record.assert_called_with("EXIT")
            assert not pending.exists()
        assert launch(install + 'exec sleep 30', timeout=1.2) == 1
        record.assert_called_with("TIMEOUT")
        assert launch('false', "native") == 1
        record.assert_called_with("FAIL")
        assert launch('''test "$AEGIS_VIEW:$AEGIS_SAFE:$AEGIS_CONFIRM:$AEGIS_WATCH:$AEGIS_CLASSIC" = native:1:1:1:0
            echo PAINT > "$AEGIS_STAGE"
            sleep .3
            echo READY > "$AEGIS_STAGE"
            for i in 1 2 3 4 5 6; do touch "$(dirname "$AEGIS_STAGE")/pulse"; sleep .3; done''') == 0
        assert not pending.exists()
        assert launch('test "$AEGIS_CONFIRM" = 0; echo READY > "$AEGIS_STAGE"; sleep .5') == 0
        assert launch(classic, "safe") == 0
        assert launch('test "$AEGIS_CONFIRM:$AEGIS_CLASSIC:$AEGIS_SAFE" = 1:0:0; echo READY > "$AEGIS_STAGE"', "native") == 0
        pending.touch()
        assert launch('test "$AEGIS_CONFIRM" = 1; echo READY > "$AEGIS_STAGE"') == 0
        assert launch('head -c 131072 /dev/zero; echo fim >&2; echo READY > "$AEGIS_STAGE"') == 0
        tail = (root/"aegis-x11.log").read_bytes()
        assert len(tail) == watch.TAIL_LIMIT and tail.endswith(b"fim\n")
        with patch.object(watch.platform, "machine", return_value="armv7l"):
            assert launch('test "$AEGIS_WATCH:$AEGIS_CLASSIC:$AEGIS_SAFE" = 0:0:0; echo READY > "$AEGIS_STAGE"; sleep .9') == 0
        record.assert_called_with("EXIT")
    print("B+ · tempo, confirmação, congelamento, falha, inatividade e retorno OK")
