"""Interactive AEGIS ARMv6 guest on Windows x64. All paths belong to the lab."""
from contextlib import contextmanager
import ctypes
import hashlib
from threading import Thread
from queue import Empty, Queue
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import mkstemp


MEDIA = {"kernel.img", "bplus.dtb", "base.qcow2", "origem.txt"}
KERNEL_ARGS = (
    "earlycon=pl011,0x20201000 console=tty1 console=ttyAMA0,115200 "
    "root=/dev/mmcblk0p2 rootfstype=ext4 rootwait rw loglevel=7 panic=1 oops=panic "
    "systemd.show_status=yes systemd.mask=serial-getty@ttyAMA0.service "
    # With TCG and a USB hub, udev may take over 90 s to enumerate the boot volume.
    # This image already has the locked, preconfigured aegis kiosk account.
    "systemd.mask=userconfig.service "
    "systemd.default_device_timeout_sec=360s systemd.default_timeout_start_sec=360s "
    "dwc_otg.lpm_enable=0 dwc_otg.fiq_enable=0 dwc_otg.fiq_fsm_enable=0"
)


def regular(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError(f"Arquivo ausente ou inesperado: {path.name}")


def verify(root, expected):
    manifest = root / "SHA256SUMS"
    regular(manifest)
    data = manifest.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Lista de arquivos incorreta. Extraia o pacote completo novamente.")
    seen = set()
    for line in data.decode("ascii").splitlines():
        digest, name = line.split("  ", 1)
        if name not in MEDIA | {"initramfs"} or name in seen or not re.fullmatch("[a-f0-9]{64}", digest):
            raise ValueError("Lista de arquivos inválida.")
        seen.add(name)
        regular(root / name)
        with (root / name).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError(f"Arquivo alterado: {name}. Extraia o pacote completo novamente.")
    if not MEDIA.issubset(seen):
        raise ValueError("Pacote incompleto.")
    return "initramfs" in seen


def qemu_dir():
    folders = [Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "qemu",
               Path(r"C:\msys64\ucrt64\bin"), Path(r"C:\msys64\mingw64\bin")]
    for folder in folders:
        if folder.is_absolute() and all((folder / name).is_file()
                                       for name in ("qemu-system-arm.exe", "qemu-img.exe")):
            return folder
    raise ValueError("Instale o QEMU x64 com suporte ARM. Consulte LEIA-ME.txt.")


def profile(root, tools):
    # A fixed relative backing name keeps the extracted directory portable.
    disk = root / "perfil.qcow2"
    if not os.path.lexists(disk):
        fd, filename = mkstemp(dir=root, suffix=".qcow2")
        os.close(fd)
        tmp = Path(filename)
        try:
            subprocess.run([tools / "qemu-img.exe", "create", "-q", "-f", "qcow2",
                            "-F", "qcow2", "-b", "base.qcow2", tmp.name], check=True, cwd=root)
            tmp.rename(disk)
        finally:
            tmp.unlink(missing_ok=True)
    regular(disk)
    if virtual_size(root / "base.qcow2") != virtual_size(disk, overlay=True):
        raise ValueError("Este perfil pertence a outro disco.")


def virtual_size(path, overlay=False):
    """Reject a redirected backing store or external data file before launch."""
    with path.open("rb") as f:
        data = f.read(104)
        if len(data) != 104 or data[:8] != b"QFI\xfb\x00\x00\x00\x03":
            raise ValueError(f"Disco virtual inválido: {path.name}")
        offset, length, bits, size = struct.unpack_from(">QIIQ", data, 8)
        if not 9 <= bits <= 21 or not size or struct.unpack_from(">Q", data, 72)[0] & 4:
            raise ValueError("Formato de disco inesperado.")
        if overlay:
            if length != len(b"base.qcow2") or not 104 <= offset <= (1 << bits) - length:
                raise ValueError("Referência do perfil inválida.")
            f.seek(offset)
            if f.read(length) != b"base.qcow2":
                raise ValueError("O perfil não aponta para a base local.")
        elif offset or length:
            raise ValueError("Base dependente de outro arquivo.")
        return size


def command(tools, initramfs):
    args = [tools / "qemu-system-arm.exe", "-name", "AEGIS Lab", "-M", "raspi1ap",
            "-accel", "tcg", "-m", "512M", "-kernel", "kernel.img", "-dtb", "bplus.dtb",
            "-append", KERNEL_ARGS, "-nic", "none", "-no-reboot",
            "-drive", "file=perfil.qcow2,if=sd,format=qcow2",
            "-device", "usb-hub", "-device", "usb-kbd,id=keyboard", "-device", "usb-tablet,id=pointer"]
    if initramfs:
        args += ["-initrd", "initramfs"]
    return args


@contextmanager
def exclusive(root):
    # Windows releases the lock automatically, including when the launcher is killed.
    import msvcrt
    path = root / "sessao.lock"
    if os.path.lexists(path):
        regular(path)
    with path.open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as e:
            raise ValueError("Já existe uma sessão nesta pasta.") from e
        yield


class Monitor:
    def __init__(self, process):
        self.process = process
        self.lines = Queue()
        def receive():
            for line in process.stdout:
                self.lines.put(line)
            self.lines.put(None)
        Thread(target=receive, daemon=True).start()
        self.wait_for("QMP")
        self.request("qmp_capabilities")

    def wait_for(self, field):
        while True:
            try:
                line = self.lines.get(timeout=60)
            except Empty as error:
                raise ValueError("O QEMU não respondeu ao monitor.") from error
            if line is None:
                raise ValueError("O QEMU encerrou o monitor.")
            result = json.loads(line)
            if "error" in result:
                raise ValueError(result)
            if field in result:
                return result[field]

    def request(self, name, **params):
        msg = {"execute": name, "arguments": params}
        self.process.stdin.write((json.dumps(msg) + "\n").encode("ascii"))
        self.process.stdin.flush()
        return self.wait_for("return")

    def key(self, code):
        self.request("send-key", keys=[dict(type="qcode", data=code)], **{"hold-time": 250})


def verify_usb(monitor):
    for name in ("keyboard", "pointer"):
        if monitor.request("qom-get", path="/machine/peripheral/" + name,
                           property="realized") is not True:
            raise ValueError(f"Dispositivo USB inativo: {name}")


def check_devices(args, root):
    # Query actual device state, independent of HMP presentation and locale.
    with subprocess.Popen(args + ["-S", "-display", "none", "-qmp", "stdio",
                                  "-serial", "null", "-snapshot"], cwd=root,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as vm:
        try:
            monitor = Monitor(vm)
            verify_usb(monitor)
            monitor.request("quit")
            if vm.wait(timeout=30):
                raise ValueError("O QEMU encerrou com erro.")
        finally:
            if vm.poll() is None:
                vm.kill()


def main():
    frozen = getattr(sys, "frozen", False)
    if frozen:
        # The QEMU binaries must use their own DLLs, never the bundled Python DLLs.
        ctypes.windll.kernel32.SetDllDirectoryW(None)
    from build_hash import EXPECTED
    root = Path(sys.executable if frozen else __file__).resolve().parent
    if sys.argv[1:] not in ([], ["--verificar"]):
        raise ValueError("Abra AEGIS-Lab.exe sem parâmetros.")
    print("AEGIS Lab  |  Raspberry Pi ARMv6 virtual  |  512 MiB", flush=True)
    tools = qemu_dir()
    print("Verificando a imagem do sistema…", flush=True)
    initramfs = verify(root, EXPECTED)
    with exclusive(root):
        profile(root, tools)
        args = command(tools, initramfs)
        options = subprocess.check_output([args[0], "-display", "help"], cwd=root, timeout=30)
        display = next((item for item in ("gtk", "sdl") if item.encode() in options.split()), None)
        if not display:
            raise ValueError("O QEMU instalado precisa de vídeo GTK ou SDL.")
        if sys.argv[1:]:
            check_devices(args, root)
            print(f"Disco, CPU virtual em pausa, vídeo {display} e dispositivos USB verificados.")
            return
        print("A primeira abertura pode levar vários minutos. Ao ver a biblioteca, pressione Enter.")
        print("Use F10 e a opção 6 para desligar. Mantenha este terminal aberto.", flush=True)
        subprocess.run(args + ["-display", display + ",gl=off", "-monitor", "none", "-serial", "null"],
                       cwd=root, check=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print("Não foi possível abrir o AEGIS Lab.", error, file=sys.stderr)
        if not sys.argv[1:] and sys.stdin.isatty():
            input("Pressione Enter para fechar. ")
        sys.exit(1)
