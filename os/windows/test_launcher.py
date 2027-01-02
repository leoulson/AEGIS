"""Local tests do not require QEMU or a physical disk."""
from hashlib import sha256
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import Mock

import launcher


def fake_disk(name=b"", external=0):
    data = bytearray(512)
    data[:8] = b"QFI\xfb\x00\x00\x00\x03"
    struct.pack_into(">QIIQ", data, 8, 256 if name else 0, len(name), 16, 1 << 32)
    struct.pack_into(">Q", data, 72, external)
    data[256:256+len(name)] = name
    return data


class LauncherTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.manifest = self.root / "SHA256SUMS"
        self.disk = self.root / "perfil.qcow2"
        for name in launcher.MEDIA:
            (self.root / name).write_bytes(fake_disk() if name == "base.qcow2" else b"1")
        self.disk.write_bytes(fake_disk(b"base.qcow2"))

    def write_manifest(self, names):
        self.manifest.write_text("".join(
            f"{sha256((self.root / name).read_bytes()).hexdigest()}  {name}\n" for name in names
        ), encoding="ascii")
        return sha256(self.manifest.read_bytes()).hexdigest()

    def test_optional_initrd(self):
        self.assertFalse(launcher.verify(self.root, self.write_manifest(launcher.MEDIA)))
        (self.root / "initramfs").write_bytes(b"ramdisk")
        self.assertTrue(launcher.verify(self.root, self.write_manifest(launcher.MEDIA | {"initramfs"})))

    def test_reject_missing_extra_duplicate_and_altered(self):
        for names in (launcher.MEDIA - {"base.qcow2"}, launcher.MEDIA | {"perfil.qcow2"},
                      [*launcher.MEDIA, "kernel.img"]):
            with self.assertRaises(ValueError):
                launcher.verify(self.root, self.write_manifest(names))
        digest = self.write_manifest(launcher.MEDIA)
        (self.root / "kernel.img").write_bytes(b"0")
        with self.assertRaises(ValueError):
            launcher.verify(self.root, digest)
        with self.assertRaises(ValueError):
            launcher.verify(self.root, "0"*64)

    def test_profile_retained_and_external_backing_rejected(self):
        launcher.profile(self.root, self.root)
        self.assertEqual(self.disk.read_bytes(), fake_disk(b"base.qcow2"))
        for data in (b"junk", fake_disk(), fake_disk(b"else.qcow2"),
                     fake_disk(b"base.qcow2", 4), fake_disk(b"../base.qcow2")):
            self.disk.write_bytes(data)
            with self.assertRaises(ValueError):
                launcher.profile(self.root, self.root)

    def test_qmp_checks_both_devices(self):
        monitor = Mock()
        monitor.request.side_effect = [True, True]
        launcher.verify_usb(monitor)
        self.assertEqual([c.kwargs["path"] for c in monitor.request.call_args_list],
                         ["/machine/peripheral/keyboard", "/machine/peripheral/pointer"])
        for responses in ([False], [True, False], [True, "false"]):
            monitor.request.side_effect = responses
            with self.assertRaises(ValueError):
                launcher.verify_usb(monitor)

    def test_only_virtual_devices(self):
        args = launcher.command(self.root, False)
        self.assertEqual(args[args.index("-nic")+1], "none")
        params = args[args.index("-append")+1].split()
        self.assertIn("systemd.default_device_timeout_sec=360s", params)
        self.assertIn("systemd.default_timeout_start_sec=360s", params)
        self.assertEqual(args.count("-drive"), 1)
        self.assertEqual(args[args.index("-drive")+1], "file=perfil.qcow2,if=sd,format=qcow2")
        self.assertIn("usb-kbd,id=keyboard", args)
        self.assertIn("usb-tablet,id=pointer", args)
        self.assertNotIn("-initrd", args)
        self.assertIn("-initrd", launcher.command(self.root, True))


if __name__ == "__main__":
    main()
