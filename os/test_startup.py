"""Hardware-independent simulations of the application's supervisor and exporter."""
from io import BytesIO
import os
from pathlib import Path
import sys
import subprocess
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
    assert bootlog.video(root) == "HDMI sem dados DRM"
    assert "sem dados" in bootlog.micro_sd(root)
    sd = root/"block/mmcblk0"
    (sd/"device").mkdir(parents=True)
    (sd/"device/type").write_text("SD\n")
    (sd/"size").write_text("16777216\n")
    (sd/"ro").write_text("1\n")
    assert "8192 MiB, RO=1" in bootlog.micro_sd(root)
    (sd/"ro").write_text("unknown")
    assert "RO=?" in bootlog.micro_sd(root)
    available = root/"meminfo"
    assert bootlog.memory(available) == -1
    available.write_text("MemAvailable:   225280 kB\n")
    assert bootlog.memory(available) == 220
    dev = root/"dev"
    (dev/"dri").mkdir(parents=True)
    assert watch.video_config(dev) == "aegis-safe.conf"
    (dev/"fb0").touch()
    assert watch.video_config(dev) == "aegis-fbdev.conf"
    (dev/"dri/card1").touch()
    assert watch.video_config(dev) == "aegis-safe.conf"
    hdmi = root/"drm/card0-HDMI-A-1"
    hdmi.mkdir(parents=True)
    (hdmi/"status").write_text("connected\n")
    (hdmi/"modes").write_text("1280x720\n640x480\n")
    fb = root/"graphics/fb0"
    fb.mkdir(parents=True)
    (fb/"virtual_size").write_text("800,480\n")
    assert bootlog.video(root) == "HDMI 1 conectado, primeiro modo anunciado 1280x720 | fb0 virtual 800x480"
    (hdmi/"status").write_text("disconnected\n")
    assert "desconectado" in bootlog.video(root) and "1280" not in bootlog.video(root)
    (hdmi/"status").write_text("invalid-value")
    assert "invalid-value" not in bootlog.video(root)
    with patch.object(bootlog.time, "sleep"):
        with patch.object(bootlog, "save", wraps=bootlog.save) as save, \
                patch.object(os, "fdatasync", wraps=os.fdatasync) as sync:
            bootlog.events(BytesIO(b"SAFE\nX11\nAPP\nVERIFY\nGTK\n"), run, state, fat)
            assert sum(c.args[0] == state/"AEGIS.TXT" for c in save.call_args_list) == 1
            assert sync.call_count == 5
            assert (run/"AEGIS.TXT").read_bytes() == (state/"AEGIS.TXT").read_bytes()
        assert b"GTK" in (state/"AEGIS.TXT").read_bytes()
        assert not list(fat.iterdir())
        bootlog.events(BytesIO(b"CLASSIC\nuser query\nPAINT\nUNSEEN\n"), run, state, fat)
        assert not list(fat.iterdir())
        previous = (state/"AEGIS.TXT").read_bytes()
        assert b"GTK" in (state/"ANTERIOR.TXT").read_bytes()
        assert b"0.5.0-alpha" in previous and b"CLASSIC" in previous
        assert b"UNSEEN" in previous and b"user query" not in previous
        assert "UNSEEN" in bootlog.summary(state/"AEGIS.TXT")
        assert "Sem registro de encerramento" in bootlog.summary(state/"ANTERIOR.TXT")
        assert "indisponível" in bootlog.summary(state/"absent")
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
        bootlog.events(BytesIO(b"AUTO\nREADY\nEXIT\nSAFE\nX11\nPAINT\nUNSEEN\nRESCUE\n"), run, state, fat)
        report = bootlog.summary(run/"AEGIS.TXT")
        assert "SAFE" in report and "UNSEEN" in report and "PAINT" in report
        assert "automatico" in report and "EXIT" not in report
        assert (fat/"AEGIS.TXT").read_bytes() == old
        (run/"malformed").write_bytes(b"1.0s SAFE X 230 MiB disponiveis\n"
                                      b"junk X11 skip 2 MiB disponiveis\n"
                                      b"nan X11 skip 2 MiB disponiveis\n"
                                      b"3.5s GTK X 210 MiB disponiveis\n"
                                      b"3.8s FAIL X 220 MiB disponiveis\n")
        report = bootlog.summary(run/"malformed")
        assert "GTK (+2.5 s)" in report and "210 MiB" in report and "skip" not in report
        trace = run/"timings"
        trace.write_text("8.0s SAFE X 300 MiB disponiveis\n"
                         "10.5s PAINT X 206 MiB disponiveis\n"
                         "16.0s READY X 201 MiB disponiveis\n"
                         "88.1s VERIFY X 198 MiB disponiveis\n"
                         "93.4s READY X 204 MiB disponiveis\n"
                         "95.4s EXIT X 240 MiB disponiveis\n")
        report = bootlog.summary(trace)
        assert "(PAINT) em 2.5 s" in report and "(READY) em 8.0 s" in report
        assert "confirmação: 5.5 s" in report and "198 MiB" in report
        with trace.open("a") as out:
            out.write("100.0s SAFE X 290 MiB disponiveis\n"
                      "101.5s READY X 201 MiB disponiveis\n"
                      "103.0s STALL X 196 MiB disponiveis\n"
                      "104.0s RESCUE X 250 MiB disponiveis\n"
                      "106.0s TEXTERR X 255 MiB disponiveis\n")
        report = bootlog.summary(trace)
        assert "(READY) em 1.5 s" in report and "Sem registro separado" in report
        assert "Falha ao abrir o leitor" in report and "confirmação:" not in report
        with patch.object(os, "fdatasync", side_effect=OSError("sync")):
            bootlog.events(BytesIO(b"SAFE\nGTK\n"), run, state, fat)
            assert (run/"AEGIS.TXT").read_bytes() == (state/"AEGIS.TXT").read_bytes()
        bootlog.events(BytesIO(b"X11\n" * 100), run, state, fat)
        assert len((state/"AEGIS.TXT").read_bytes().splitlines()) == 33
    print("Registro limitado, última etapa antes de PAINT, exportação e bootfs ausente OK")

    with patch.object(watch, "record") as record, patch.object(watch.platform, "machine", return_value="armv6l"), \
            patch.object(bootlog, "memory", return_value=220) as available:
        def launch(script, mode="auto", timeout=2):
            return watch.supervise(mode, ["sh", "-ec", script], timeout, confirmation=.6, stall=.7)

        pending = root/".local/state/aegis/video-pending"
        pending.parent.mkdir(parents=True)
        (pending.parent/"safe-049-ok").touch()
        confirmed = pending.parent/"safe-050-alpha-ok"
        ack = 'touch "$(dirname "$AEGIS_STAGE")/pulse"; echo READY > "$AEGIS_STAGE"'
        assert launch('test "$AEGIS_CONFIRM" = 1; echo READY > "$AEGIS_STAGE"') == 1
        record.assert_called_with("NOACK")
        assert not confirmed.exists() and pending.exists()
        assert pending.read_text().strip() == "1"
        assert watch.supervise("safe", [str(root/"absent-startx")]) == 1
        record.assert_called_with("STARTERR")
        assert pending.read_text().strip() == "2"
        with patch("builtins.print") as output:
            assert launch('echo "(EE) no screens found secret"; exit 1') == 1
            assert "entrada HDMI" in str(output.call_args_list)
            assert "secret" not in str(output.call_args_list)
        classic = 'test "$AEGIS_SAFE:$AEGIS_CLASSIC:$AEGIS_CONFIRM" = 1:1:1; ' + ack
        assert launch(classic, "safe") == 0
        assert call("CLASSIC") in record.call_args_list
        assert not pending.exists()
        assert launch('test "$AEGIS_LEAN:$AEGIS_CLASSIC:$AEGIS_CONFIRM:$AEGIS_SAFE:$MALLOC_ARENA_MAX" = 1:0:1:1:1; ' + ack, "lean") == 0
        assert call("LEAN") in record.call_args_list
        available.return_value = 219
        assert launch('test "$AEGIS_LEAN:$AEGIS_SAFE:$MALLOC_ARENA_MAX" = 1:1:1; ' + ack) == 0
        available.return_value = 220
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
            assert launch(ack + '; ' + install + followup) == 0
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
        with patch.object(watch, "sync_folder", wraps=watch.sync_folder) as sync:
            assert launch('test "$AEGIS_CONFIRM" = 0; echo READY > "$AEGIS_STAGE"; sleep .5') == 0
            assert sync.call_args_list == [call(pending.parent), call(pending.parent)]
        # A power loss can leave the attempt in its temporary file. The old
        # display confirmation must not be reused in this case.
        pending.with_suffix(".new").touch()
        assert launch('test "$AEGIS_CONFIRM" = 1; ' + ack) == 0
        assert confirmed.is_file() and not pending.with_suffix(".new").exists()
        assert launch(classic, "safe") == 0
        assert launch('test "$AEGIS_CONFIRM:$AEGIS_CLASSIC:$AEGIS_SAFE" = 1:0:0; ' + ack, "native") == 0
        pending.touch()
        assert confirmed.exists()
        assert launch(classic, "safe") == 0
        assert not confirmed.exists()
        assert launch('test "$AEGIS_CONFIRM" = 1; ' + ack) == 0
        assert confirmed.exists()
        assert launch('head -c 131072 /dev/zero; echo fim >&2; echo READY > "$AEGIS_STAGE"') == 0
        tail = (root/"aegis-x11.log").read_bytes()
        assert len(tail) == watch.TAIL_LIMIT and tail.endswith(b"fim\n")
        with patch.object(watch.platform, "machine", return_value="armv7l"):
            assert launch('test "$AEGIS_WATCH:$AEGIS_CLASSIC:$AEGIS_SAFE" = 0:0:0; echo READY > "$AEGIS_STAGE"; sleep .9') == 0
        record.assert_called_with("EXIT")
    print("B+ · tempo, confirmação, congelamento, falha, inatividade e retorno OK")

    # Execute the real console dispatch without launching X or reading the host card.
    script = Path(__file__).with_name("files").joinpath("console").read_text()
    script = (script.replace("/usr/bin/python3", "mock_client")
              .replace("/boot/firmware/", "$HOME/boot/")
              .replace("/opt/aegis", "$HOME")
              .replace("/proc/device-tree/model", "/dev/null"))
    setup = """
stty() { :; }
read() {
    if [[ $1 != -rst ]]; then
        if [[ $retry = yes ]]; then retry=no; option=1; return 0; fi
        exit 0
    fi
    if [[ $2 = 8 && $4 = 1 && $5 = choice ]]; then
        if [[ $safe = yes ]]; then choice=7; return 0; fi
        return 142
    fi
    if [[ $2 = 8 && $cancel = yes ]]; then return 0; fi
    return 142
}
mock_client() {
    echo "CLIENT $2"
    if [[ $2 = auto || $2 = safe ]]; then return "$xresult"; fi
    if [[ $2 = aegis.reader ]]; then return "$reader_result"; fi
    return 0
}
"""

    def boot(fail=True, cancel=False, retry=False, reader_result=0, safe=False):
        proc = subprocess.run(["bash", "-c", setup + script], capture_output=True, text=True,
                              env=dict(os.environ, xresult=str(int(fail)), cancel="yes" if cancel else "no",
                                       retry="yes" if retry else "no", reader_result=str(reader_result),
                                       safe="yes" if safe else "no"),
                              check=True, timeout=3)
        assert proc.stdout.count("Recuperação offline") == 1 + int(retry)
        return [line.removeprefix("CLIENT ") for line in proc.stdout.splitlines() if line.startswith("CLIENT ")]

    assert boot(fail=False) == ["auto"]
    assert boot() == ["auto", "rescue", "aegis.reader"]
    assert boot(cancel=True) == ["auto", "cancel"]
    assert boot(retry=True) == ["auto", "rescue", "aegis.reader", "auto"]
    assert boot(cancel=True, retry=True) == ["auto", "cancel", "auto"]
    assert boot(reader_result=1) == ["auto", "rescue", "aegis.reader", "texterr"]
    (fat/"AEGIS-LEAN.TXT").touch()
    assert boot() == ["lean"]
    (fat/"AEGIS-SAFE.TXT").touch()
    assert boot() == ["safe", "rescue", "aegis.reader"]
    pending.with_suffix(".new").touch()
    assert boot() == ["rescue", "aegis.reader"]
    pending.with_suffix(".new").unlink()
    pending.touch()
    assert boot() == ["rescue", "aegis.reader"]
    assert boot(cancel=True) == ["cancel"]
    pending.write_text("2\n")
    assert boot() == ["rescue", "aegis.reader"]
    assert boot(safe=True) == ["safe", "rescue", "aegis.reader"]
    assert boot(fail=False, safe=True) == ["safe"]
    (fat/"AEGIS-TEXT.TXT").touch()
    assert boot() == ["text", "aegis.reader"]
    print("Console · resgate automático em texto, cancelamento, prioridade e retorno sem repetição OK")
