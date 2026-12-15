"""What the system says about a boot: identity, phase timing, the journal, how boots ended.

Every external command goes through `run`, which tests replace.
"""

from __future__ import annotations

import json
import lzma
import os
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path


def run(args: list[str], timeout: float = 60, stdin: str | None = None) -> str:
    """A command's stdout; "" when it can't run (missing, timed out). Never raises."""
    try:
        r = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=timeout, input=stdin)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout


def call(args: list[str], timeout: float = 60) -> int:
    """A command's exit code; 127 when it can't run."""
    try:
        return subprocess.run(args, capture_output=True, timeout=timeout).returncode
    except (OSError, subprocess.TimeoutExpired):
        return 127


def read(p: str | Path) -> str:
    try:
        return Path(p).read_text(errors="replace")
    except OSError:
        return ""


def os_release() -> dict[str, str]:
    return dict(re.findall(r'^(\w+)="?([^"\n]*)"?', read(os.environ.get("BASHOS_BOOT_OS_RELEASE", "/etc/os-release")),
                           re.M))


def fmt_s(v: float | None) -> str:
    if v is None:
        return "–"
    return f"{v:.1f} s" if v < 120 else f"{int(v // 60)} min {v % 60:.0f} s"


def ago(sec: float) -> str:
    sec = abs(sec)
    if sec < 90:
        return f"{sec:.0f} s"
    if sec < 5400:
        return f"{sec / 60:.0f} min"
    if sec < 172800:
        return f"{sec / 3600:.1f} h"
    return f"{sec / 86400:.1f} days"


def boot_info() -> dict:
    osr = os_release()
    m = re.search(r"^btime (\d+)", read("/proc/stat"), re.M)
    return {
        "boot_id": read("/proc/sys/kernel/random/boot_id").strip().replace("-", ""),
        "boot_time": int(m.group(1)) if m else int(time.time()),
        "hostname": os.uname().nodename,
        "os": osr.get("VERSION_ID") or osr.get("VERSION", "?"), "os_id": osr.get("ID", "?"),
        "build": osr.get("BUILD_ID", ""), "pretty": osr.get("PRETTY_NAME", ""),
        "kernel": os.uname().release,
        "bios": read("/sys/class/dmi/id/bios_version").strip(),
        "captured_at": time.time(),
        "uptime": float((read("/proc/uptime").split() or ["0"])[0]),
    }


def show(props: list[str], unit: str | None = None, user: bool = False) -> dict:
    """`systemctl show -p …`, numbers as ints."""
    out = run(["systemctl", *(["--user"] if user else []), "show", "-p", ",".join(props), *([unit] if unit else [])])
    vals = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
    return {k: int(v) if v.isdigit() else v for k, v in vals.items()}


def timing() -> dict:
    """Phase durations from the system manager, plus when the graphical session came up (seconds after kernel
    start)."""
    keys = ("FirmwareTimestampMonotonic", "LoaderTimestampMonotonic", "InitRDTimestampMonotonic",
            "UserspaceTimestampMonotonic", "FinishTimestampMonotonic")
    p = show(list(keys))
    fw, ld, ird, us, fin = (int(p.get(k) or 0) for k in keys)
    t = {
        "firmware": (fw - ld) / 1e6 if fw else None,
        "loader": ld / 1e6 if ld else None,
        "kernel": (ird or us) / 1e6 if (ird or us) else None,
        "initrd": (us - ird) / 1e6 if ird else None,
        "userspace": (fin - us) / 1e6 if fin else None,
        "system_ready": fin / 1e6 if fin else None,
    }
    t["total"] = sum(v for k, v in t.items() if k in ("firmware", "loader", "kernel", "initrd", "userspace") and v)
    g = int(show(["ActiveEnterTimestampMonotonic"], "graphical.target").get("ActiveEnterTimestampMonotonic") or 0)
    t["graphical_target"] = g / 1e6 if g else None
    u = show(["UserspaceTimestampMonotonic", "FinishTimestampMonotonic"], user=True)
    t["user_manager_start"] = int(u.get("UserspaceTimestampMonotonic") or 0) / 1e6 or None
    t["user_manager_ready"] = int(u.get("FinishTimestampMonotonic") or 0) / 1e6 or None
    v = int(show(["ActiveEnterTimestampMonotonic"], "graphical-session.target", user=True)
            .get("ActiveEnterTimestampMonotonic") or 0)
    t["desktop_ready"] = v / 1e6 if v else None
    return t


FIELDS = ["MESSAGE", "PRIORITY", "SYSLOG_IDENTIFIER", "_COMM", "_SYSTEMD_UNIT", "_SYSTEMD_USER_UNIT", "UNIT",
          "USER_UNIT", "_TRANSPORT", "_SOURCE_MONOTONIC_TIMESTAMP", "CONTAINER_NAME"]


def text(v) -> str:
    """A journal field as text. `journalctl -o json` prints a value that isn't printable UTF-8 as a list of bytes, a
    field the entry carries more than once as a list of its values (the first is kept), and one over 4 KiB as null."""
    if isinstance(v, list):
        if all(isinstance(b, int) for b in v):
            return bytes(b for b in v if 0 <= b < 256).decode(errors="replace")
        return text(v[0])
    return "" if v is None else str(v)


def number(v, default: int = 0) -> int:
    s = text(v)
    return int(s) if s.isascii() and s.isdigit() else default


def parse_entry(j: dict) -> dict:
    """One `journalctl -o json` record as an entry, every field a string. Kernel lines carry their own timestamp: the
    journal stamps the early ones with its own start, tens of seconds late."""
    f = {k: text(j.get(k)) for k in FIELDS}
    kernel = f["_TRANSPORT"] == "kernel"
    msg = f["MESSAGE"].rstrip()
    if kernel and f["SYSLOG_IDENTIFIER"] not in ("", "kernel"):
        # A userspace write to /dev/kmsg (the firmware guard's refusal, early systemd): journald moves its "tag:"
        # prefix into SYSLOG_IDENTIFIER. Put it back, so the line reads as dmesg shows it.
        msg = f"{f['SYSLOG_IDENTIFIER']}: {msg}"
    mono = number(j.get("__MONOTONIC_TIMESTAMP"))
    if kernel and number(f["_SOURCE_MONOTONIC_TIMESTAMP"], -1) >= 0:
        mono = number(f["_SOURCE_MONOTONIC_TIMESTAMP"])
    return {
        "t": mono / 1e6, "rt": number(j.get("__REALTIME_TIMESTAMP")) / 1e6, "prio": number(f["PRIORITY"], 6),
        "ident": "kernel" if kernel else (f["CONTAINER_NAME"] or f["SYSLOG_IDENTIFIER"] or f["_COMM"] or "?"),
        "container": bool(f["CONTAINER_NAME"]), "kernel": kernel, "msg": msg,
        "unit": f["UNIT"], "user_unit": f["USER_UNIT"], "src_unit": f["_SYSTEMD_USER_UNIT"] or f["_SYSTEMD_UNIT"],
    }


def journal(boot: str, until: float | None) -> list[dict]:
    """This boot's journal as entries sorted by true time since kernel start."""
    args = ["journalctl", "-b", boot, "-o", "json", "--no-pager", f"--output-fields={','.join(FIELDS)}"]
    if until:
        args.append(f"--until=@{int(until)}")
    entries = []
    for line in run(args, timeout=300).splitlines():
        try:
            j = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(j, dict):
            entries.append(parse_entry(j))
    entries.sort(key=lambda e: e["t"])
    return entries


def line(e: dict) -> str:
    return f"{e['t']:10.3f} {datetime.fromtimestamp(e['rt']):%H:%M:%S} <{e['prio']}> {e['ident']}: {e['msg']}"


def save_xz(path: Path, entries: list[dict]) -> None:
    with lzma.open(path, "wt", preset=6) as f:
        for e in entries:
            f.write(line(e) + "\n")


def journal_oldest() -> float | None:
    """Time of the oldest entry in the system journal: how far back it reaches."""
    # the head of the forward listing; `head` closing the pipe stops journalctl early
    first = run(["sh", "-c", "journalctl --system -o short-unix -q --no-pager | head -n 1"], timeout=60)
    try:
        return float(first.split()[0]) if first.strip() else None
    except (ValueError, IndexError):
        return None


def list_boots() -> list[dict]:
    try:
        return json.loads(run(["journalctl", "--list-boots", "-o", "json", "--no-pager"]) or "[]")
    except json.JSONDecodeError:
        return []


def wtmp_previous() -> tuple[bool | None, float | None, str]:
    """wtmp writes a 'shutdown' record on a clean shutdown; a reboot record right after another means none came.
    Returns (clean, start of the previous boot, the rows)."""
    out = run(["last", "-x", "-F", "-n", "8", "reboot", "shutdown"])
    rows = [r for r in out.splitlines() if r.startswith(("reboot", "shutdown"))]
    if len(rows) < 2:
        return None, None, out
    start = None
    prev = [r for r in rows if r.startswith("reboot")][1:2]
    if prev and (m := re.search(r"\w{3} \w{3} +\d+ \d\d:\d\d:\d\d \d{4}", prev[0])):
        start = datetime.strptime(re.sub(" +", " ", m.group(0)), "%a %b %d %H:%M:%S %Y").timestamp()
    return rows[1].startswith("shutdown"), start, "\n".join(rows[:4])


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    for text in read(path).splitlines():
        try:
            rows.append(json.loads(text))
        except json.JSONDecodeError:
            pass
    return rows


def load_json(path: Path) -> dict:
    try:
        return json.loads(read(path) or "{}")
    except json.JSONDecodeError:
        return {}


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, default=str))
    tmp.replace(path)
