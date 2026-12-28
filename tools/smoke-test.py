#!/usr/bin/env python3
"""Boot the Tvara OS live ISO in QEMU and check that it reaches a working desktop.

Usage: smoke-test.py <iso> <output-dir>

Phase 1 boots the ISO through UEFI firmware exactly as a PC would and takes
screenshots (tests the boot loader path).
Phase 2 boots the same ISO with a serial console, logs in as the live user and
runs checks inside the guest (desktop running, branding, browsers, boot time).

What this cannot test: real GPU drivers (the VM has no AMD/Intel/NVIDIA GPU),
Wi-Fi/Bluetooth hardware, Secure Boot, and the Calamares install flow.
"""
import glob
import os
import re
import select
import shutil
import socket
import subprocess
import sys
import time

ISO = os.path.abspath(sys.argv[1])
OUT = os.path.abspath(sys.argv[2])
os.makedirs(OUT, exist_ok=True)
WORK = os.path.join(OUT, "work")
os.makedirs(WORK, exist_ok=True)

KVM = os.access("/dev/kvm", os.R_OK | os.W_OK)
ACCEL = ["-accel", "kvm", "-cpu", "host"] if KVM else ["-accel", "tcg", "-cpu", "max"]
SLOW = 1 if KVM else 6  # timeouts multiplier without hardware virtualisation
with open("/proc/meminfo") as _f:
    _total_mb = int(_f.readline().split()[1]) // 1024
VM_RAM_MB = max(3072, min(6144, _total_mb - 2500))
LIVE_USER, LIVE_PASS = "tvara", "live"

results = []  # (name, ok, detail, required)


def record(name, ok, detail="", required=True):
    results.append((name, bool(ok), detail.strip(), required))
    print(f"[{'PASS' if ok else ('FAIL' if required else 'WARN')}] {name}: {detail.strip()[:300]}", flush=True)


def start_qemu(tag, extra):
    mon = os.path.join(WORK, f"{tag}-mon.sock")
    ser = os.path.join(WORK, f"{tag}-serial.sock")
    pid = os.path.join(WORK, f"{tag}.pid")
    for f in (mon, ser, pid):
        if os.path.exists(f):
            os.remove(f)
    cmd = ["qemu-system-x86_64", *ACCEL, "-m", str(VM_RAM_MB), "-smp", "2", "-machine", "q35",
           "-cdrom", ISO, "-vga", "std", "-display", "none",
           "-nic", "user,model=virtio-net-pci",
           "-serial", f"unix:{ser},server,nowait",
           "-monitor", f"unix:{mon},server,nowait",
           "-daemonize", "-pidfile", pid, *extra]
    subprocess.run(cmd, check=True)
    return mon, ser, pid


def stop_qemu(pidfile):
    try:
        with open(pidfile) as f:
            os.kill(int(f.read().strip()), 15)
    except (OSError, ValueError):
        pass
    time.sleep(3)


def hmp(mon, command):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(mon)
    time.sleep(0.5)
    s.recv(65536)
    s.sendall((command + "\n").encode())
    time.sleep(3)
    s.close()


def screenshot(mon, name):
    path = os.path.join(OUT, name)
    hmp(mon, f"screendump {path} -f png")
    return os.path.exists(path) and os.path.getsize(path) > 0


def ocr(name):
    """Text visible in a screenshot, so the log shows what was on screen."""
    path = os.path.join(OUT, name)
    if not os.path.exists(path) or not shutil.which("tesseract"):
        return ""
    r = subprocess.run(["tesseract", path, "-", "--psm", "11"], capture_output=True, text=True)
    return " / ".join(line.strip() for line in r.stdout.splitlines() if len(line.strip()) > 2)[:600]


class Serial:
    def __init__(self, path, logname):
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.s.connect(path)
        self.buf = ""
        self.log = open(os.path.join(OUT, logname), "w", errors="replace")

    def send(self, text):
        self.s.sendall(text.encode())

    def read_until(self, pattern, timeout):
        rx = re.compile(pattern)
        end = time.time() + timeout
        while time.time() < end:
            m = rx.search(self.buf)
            if m:
                before, self.buf = self.buf[:m.end()], self.buf[m.end():]
                return before
            r, _, _ = select.select([self.s], [], [], 2)
            if r:
                data = self.s.recv(65536).decode(errors="replace")
                if not data:
                    break
                self.buf += data
                self.log.write(data)
                self.log.flush()
        return None

    def run(self, command, timeout=60):
        """Run a shell command in the guest; return (exit_code, output)."""
        self.buf = ""
        self.send(f"echo __B__; {command} 2>&1; echo __E__$?\n")
        out = self.read_until(r"__E__(\d+)", timeout * SLOW)
        if out is None:
            return None, "(timed out)"
        code = int(re.search(r"__E__(\d+)", out).group(1))
        body = out.split("__B__")[-1]
        body = re.sub(r"__E__\d+.*", "", body, flags=re.S).replace("\r", "").strip()
        return code, body


def phase_uefi():
    code = next((p for p in ("/usr/share/OVMF/OVMF_CODE_4M.fd", "/usr/share/OVMF/OVMF_CODE.fd") if os.path.exists(p)), None)
    vars_src = next((p for p in ("/usr/share/OVMF/OVMF_VARS_4M.fd", "/usr/share/OVMF/OVMF_VARS.fd") if os.path.exists(p)), None)
    if not code or not vars_src:
        record("UEFI firmware available", False, "OVMF not installed", required=False)
        return
    vars_copy = os.path.join(WORK, "OVMF_VARS.fd")
    shutil.copy(vars_src, vars_copy)
    mon, _, pid = start_qemu("uefi", [
        "-drive", f"if=pflash,format=raw,readonly=on,file={code}",
        "-drive", f"if=pflash,format=raw,file={vars_copy}"])
    try:
        time.sleep(12 * SLOW)
        screenshot(mon, "1-uefi-boot-menu.png")
        hmp(mon, "sendkey ret")
        time.sleep(170 * SLOW)
        ok = screenshot(mon, "2-uefi-desktop.png")
        record("UEFI boot menu (text seen on screen)", ok, ocr("1-uefi-boot-menu.png") or "(no text recognised)", required=False)
        record("UEFI boot result (text seen on screen)", ok, ocr("2-uefi-desktop.png") or "(no text recognised)", required=False)
    finally:
        stop_qemu(pid)


def phase_checks():
    subprocess.run(["7z", "e", "-y", f"-o{WORK}", ISO, "live/vmlinuz*", "live/initrd*"],
                   check=True, stdout=subprocess.DEVNULL)
    kernel = sorted(glob.glob(os.path.join(WORK, "vmlinuz*")))[0]
    initrd = sorted(glob.glob(os.path.join(WORK, "initrd*")))[0]
    append = (f"boot=live components username={LIVE_USER} hostname=tvara "
              "console=tty0 console=ttyS0,115200")
    t0 = time.time()
    mon, ser_path, pid = start_qemu("checks", ["-kernel", kernel, "-initrd", initrd, "-append", append])
    try:
        time.sleep(2)
        ser = Serial(ser_path, "serial.log")
        got = ser.read_until(r"login: ", 420 * SLOW)
        record("Boots to a login prompt", got is not None, f"{time.time() - t0:.0f}s after power-on (VM, includes ISO unpack)")
        if got is None:
            screenshot(mon, "3-checks-failed-boot.png")
            return
        # The serial console may auto-login, ask for a user, or ask for a
        # password; react to whatever it shows until there is a shell prompt.
        ser.buf = got[-200:] + ser.buf
        logged_in = False
        for _ in range(12):
            seen = ser.read_until(r"(login: (?!.*automatic login)|[Pp]assword: |[$#] )$", 15 * SLOW)
            if seen is None:
                ser.send("\n")
                continue
            if seen.rstrip().endswith(("$", "#")):
                logged_in = True
                break
            ser.send((LIVE_PASS if "assword" in seen[-12:] else LIVE_USER) + "\n")
        if logged_in:
            ser.send("stty -echo; export LC_ALL=C; sudo dmesg -n 1\n")
            time.sleep(3)
        code, out = ser.run("id -un") if logged_in else (None, "no shell prompt on the serial console")
        record("Live user can log in", code == 0 and LIVE_USER in out, out)
        if code != 0:
            screenshot(mon, "3-checks-no-login.png")
            record("Screen at failure (text seen)", False, ocr("3-checks-no-login.png"), required=False)
            return

        code, out = ser.run("grep -E '^(NAME|PRETTY_NAME|ID)=' /etc/os-release")
        record("Branded as Tvara OS", 'NAME="Tvara OS"' in out and "ID=tvara" in out, out.replace("\n", " "))

        if "Tvara" not in out:
            code, out = ser.run("ls -l /etc/os-release* /usr/lib/os-release*; dpkg-divert --list | grep os-release")
            record("Branding diagnostics", False, out.replace("\n", " | "), required=False)

        code, out = ser.run("uname -r")
        record("Kernel", code == 0, out, required=False)

        code, out = ser.run(
            "for i in $(seq 1 60); do pgrep -x plasmashell >/dev/null && break; sleep 3; done; "
            "pgrep -a -x plasmashell; pgrep -a -x sddm; pgrep -a kwin_ | head -2", timeout=240)
        record("Plasma desktop is running", "plasmashell" in out, out.replace("\n", " | "))

        code, out = ser.run("loginctl list-sessions --no-legend")
        record("Graphical session present", code == 0, out.replace("\n", " | "), required=False)

        code, out = ser.run(
            "for i in $(seq 1 40); do systemd-analyze time 2>/dev/null | grep -q 'Startup finished' && break; sleep 3; done; "
            "systemd-analyze time", timeout=180)
        record("Boot time (in VM)", "Startup finished" in out, out.replace("\n", " "), required=False)

        code, out = ser.run("systemd-analyze blame --no-pager | head -12")
        record("Slowest units", code == 0, out.replace("\n", " | "), required=False)

        code, out = ser.run("systemctl --failed --no-legend --no-pager --plain | cut -d' ' -f1")
        record("No failed system services", out.strip() == "", out.replace("\n", " | ") or "none", required=False)

        for binary, label, required in (
                ("firefox-devedition", "Firefox Developer Edition installed", True),
                ("brave-browser", "Brave installed", True),
                ("calamares", "Installer (Calamares) installed", True)):
            code, out = ser.run(f"command -v {binary}")
            record(label, code == 0, out, required=required)

        code, out = ser.run("bash -lc 'dotnet --list-sdks' | cut -d' ' -f1 | tr '\\n' ' '")
        majors = {v.split(".")[0] for v in out.split()}
        record(".NET SDKs 8, 9, 10 and 11 installed", {"8", "9", "10", "11"} <= majors, out)

        for cmd, label in (
                ("node --version", "Node.js installed"),
                ("tsc --version", "TypeScript installed"),
                ("pwsh -NoLogo -NoProfile -Command '$PSVersionTable.PSVersion.ToString()'", "PowerShell installed"),
                ("python --version", "Python installed"),
                ("vim --version | head -1", "Vim installed"),
                ("command -v filezilla", "FileZilla installed"),
                ("git --version && docker --version && podman --version", "Git, Docker and Podman installed")):
            code, out = ser.run(cmd, timeout=90)
            record(label, code == 0, out.replace("\n", " | "))

        code, out = ser.run("systemctl is-enabled tvara-firstboot-apps.service")
        record("First-boot installer (Chrome, Edge, VS Code, PyCharm) enabled", "enabled" in out, out, required=False)

        # Exercise the first-boot install path inside the live session.
        code, out = ser.run("sudo /usr/lib/tvara/install-apps vscode chrome edge >/tmp/apps.log 2>&1; echo rc=$?; "
                            "tail -n 3 /tmp/apps.log; command -v code google-chrome-stable microsoft-edge-stable", timeout=1200)
        record("First-boot install path works (VS Code, Chrome, Edge)",
               all(b in out for b in ("/code", "google-chrome-stable", "microsoft-edge-stable")),
               out.replace("\n", " | "), required=False)

        code, out = ser.run("curl -fsSL 'https://data.services.jetbrains.com/products/releases?code=PCP&latest=true&type=release' "
                            "| jq -r '.PCP[0] | .version + \" \" + .downloads.linux.link'", timeout=60)
        record("PyCharm download resolves", "https://download" in out, out, required=False)

        code, out = ser.run("sudo dkms status")
        record("NVIDIA kernel module built for this kernel", "installed" in out and "nvidia" in out, out.replace("\n", " | "))

        code, out = ser.run("ls /usr/lib/firmware/amdgpu 2>/dev/null | wc -l; ls /usr/lib/firmware/i915 2>/dev/null | wc -l")
        nums = [int(x) for x in out.split() if x.isdigit()]
        record("AMD and Intel GPU firmware present", len(nums) == 2 and all(n > 0 for n in nums), f"amdgpu files: {nums[0] if nums else '?'}, i915 files: {nums[1] if len(nums) > 1 else '?'}")

        code, out = ser.run("tail -n +2 /proc/swaps; free -m | sed -n 2p")
        record("zram swap active", "zram" in out, out.replace("\n", " | "), required=False)

        code, out = ser.run("curl -fsS -o /dev/null -m 20 https://deb.debian.org/debian/dists/trixie/Release && echo online")
        record("Network works", "online" in out, out, required=False)

        time.sleep(5)
        ok = screenshot(mon, "3-desktop.png")
        record("Desktop screenshot (text seen on screen)", ok, ocr("3-desktop.png") or "(no text recognised)", required=False)
    finally:
        stop_qemu(pid)


def write_report():
    lines = ["# Tvara OS smoke test", "",
             f"ISO: `{os.path.basename(ISO)}` · hardware virtualisation: {'KVM' if KVM else 'none (slow emulation)'}", "",
             "| Result | Check | Detail |", "|---|---|---|"]
    for name, ok, detail, required in results:
        mark = "PASS" if ok else ("FAIL" if required else "WARN")
        lines.append(f"| {mark} | {name} | {detail.replace('|', '/')[:400]} |")
    lines += ["", "Not covered: real GPU drivers, Wi-Fi/Bluetooth hardware, Secure Boot, the install flow."]
    text = "\n".join(lines) + "\n"
    with open(os.path.join(OUT, "report.md"), "w") as f:
        f.write(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as f:
            f.write(text)


try:
    phase_checks()
    phase_uefi()
finally:
    write_report()
    failed_required = [r for r in results if not r[1] and r[3]]
    log_path = os.path.join(OUT, "serial.log")
    if failed_required and os.path.exists(log_path):
        print("----- last 80 lines of the serial console -----", flush=True)
        with open(log_path, errors="replace") as f:
            print("".join(f.readlines()[-80:]), flush=True)
    shutil.rmtree(WORK, ignore_errors=True)

failed = [r for r in results if not r[1] and r[3]]
sys.exit(1 if failed or not results else 0)
