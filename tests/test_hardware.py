"""Synthetic monitor and sound-server fixtures. Nothing touches a physical device."""
from os import environ
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

from aegis import hardware as hw

VIDEO = """Screen 0: minimum 320 x 200, current 800 x 480, maximum 8192 x 8192
HDMI-1 connected primary 800x480+0+0 (normal left inverted right x axis y axis) 0mm x 0mm
   800x480       60.00*+ 59.94
   1024x768      60.00
   320x240       59.99
DP-1 disconnected (normal left inverted right x axis y axis)
"""
CURRENT = ("HDMI-1", "800x480", "normal", "60.00")
PREVIEW = ("HDMI-1", "1024x768", "left", "60.00")
SINKS = '[{"name":"a", "description":"Fones"}, {"name":"b", "description":"TV"}, {"name":"--help"}]'


class HardwareTests(unittest.TestCase):
    def test_screen_modes(self):
        info = hw.parse_video(VIDEO)
        self.assertEqual(info["current"], CURRENT)
        self.assertEqual(info["modes"], ["800x480", "1024x768"])
        self.assertEqual(info["rotations"], ["normal", "left", "right", "inverted"])
        vertical = VIDEO.replace("800x480+0+0", "480x800+0+0 right")
        self.assertEqual(hw.parse_video(vertical)["current"][2], "right")
        for invalid in ("", VIDEO * 2, VIDEO.replace("60.00*+", "60.00"),
                        VIDEO.replace("0+0 (", "0+0 x axis ("), VIDEO.replace("800x480+", "1280x720+")):
            self.assertIsNone(hw.parse_video(invalid))
        with patch.dict(environ, DISPLAY=":0", WAYLAND_DISPLAY="wayland-0"), patch.object(hw, "run") as run:
            self.assertIsNone(hw.video())
            run.assert_not_called()

    def test_stale_video_and_invalid_settings_never_write(self):
        with patch.object(hw, "video", return_value=hw.parse_video(VIDEO)), patch.object(hw, "run") as run:
            for args in [(CURRENT, "800x480", "normal"), (CURRENT, "1280x720", "normal"),
                         (CURRENT, "800x480", "left"), (CURRENT, "800x480", "bad"), (PREVIEW, "800x480", "normal")]:
                self.assertEqual(hw.change(*args, lambda: True), 2)
            run.assert_not_called()

    def test_only_explicit_confirmation_keeps_mode(self):
        for reply, result in ((True, 0), (False, 1), (BrokenPipeError(), 1)):
            with patch.object(hw, "video", side_effect=[hw.parse_video(VIDEO), {"current": PREVIEW},
                                                        {"current": CURRENT}]), patch.object(hw, "run") as run:
                self.assertEqual(hw.change(CURRENT, "1024x768", "left", Mock(side_effect=[reply])), result)
                if result:
                    run.assert_called_with("xrandr", "--output", "HDMI-1", "--mode", "800x480",
                                           "--rotate", "normal", "--rate", "60.00")
                else:
                    self.assertEqual(run.call_count, 2)

    def test_failed_dry_run_and_lost_display(self):
        with patch.object(hw, "video", return_value=hw.parse_video(VIDEO)), patch.object(hw, "run", return_value=None):
            self.assertEqual(hw.change(CURRENT, "1024x768", "left", lambda: True), 2)
        with patch.object(hw, "video", side_effect=[hw.parse_video(VIDEO), None, None]), patch.object(hw, "run") as run:
            approve = Mock(return_value=True)
            self.assertEqual(hw.change(CURRENT, "1024x768", "left", approve), 3)
            approve.assert_not_called()
            self.assertEqual(run.call_count, 3)

    def test_parent_closes_pipe_or_stalls(self):
        # Real pipe and timer, no display command or file writes.
        code = ("from aegis import hardware as h\n"
                "h.TRIAL = 0.25\n"
                "print('accepted' if h.approval() else 'rejected')\n")
        for reply in (None, b"", b"keep\n"):
            with subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE) as proc:
                if reply is not None:
                    proc.stdin.write(reply)
                    proc.stdin.close()
                proc.wait(timeout=5)
                self.assertEqual(proc.returncode, 0)
                self.assertEqual(proc.stdout.read().splitlines()[-1],
                                 b"accepted" if reply else b"rejected")

    def test_system_sinks_and_verification(self):
        with patch.object(hw, "run", side_effect=[SINKS, "a\n", "", SINKS, "b\n"]) as run:
            self.assertTrue(hw.select_output("pulse", "b"))
            run.assert_any_call("pactl", "set-default-sink", "b")
        with patch.object(hw, "run", side_effect=[SINKS, "a\n"]) as run:
            self.assertFalse(hw.select_output("pulse", "--help"))
            self.assertEqual(run.call_count, 2)

    def test_alsa_route_is_verified_by_name(self):
        route = "  ; type=INTEGER,access=rw------,values=1,min=0,max=2,step=0\n  : values=1"
        initial = [None, "bcm2835 ALSA", route]
        updated = [None, "bcm2835 ALSA", route[:-1] + "2"]
        with patch.object(hw, "run", side_effect=initial + [""] + updated) as run:
            self.assertTrue(hw.select_output("alsa", "2"))
            run.assert_any_call("amixer", "cset", "name=PCM Playback Route", "2")
        for data in ([None, None], [None, "other"], ["{", None], [None, "bcm2835", ""]):
            with patch.object(hw, "run", side_effect=data):
                self.assertEqual(hw.outputs(), (None, {}, None))
