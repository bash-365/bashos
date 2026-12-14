"""A health check made now: the summary's HEALTH NOW block. Each area is one row {label, mark, lines}; mark is
"ok", "warn" or "bad". bin/os-health (the verdict floor /health and the desktop's Health app use) supplies load,
memory and disk; the rest is what a boot is judged by: units, containers, endpoints, devices, temperatures, alerts."""

from __future__ import annotations

import glob
import json
import os
import re
import shutil
import sqlite3
import urllib.request

from . import config, journal
from .checks import usb_present

MARKS = ("ok", "warn", "bad")
VERDICT_RE = re.compile(r"^\[\s*(OK|WARN|CRIT)\s*\]\s+(\S+)\s*(.*)$")


def worse(a: str, b: str) -> str:
    return a if MARKS.index(a) >= MARKS.index(b) else b


def row(label: str, mark: str, lines: list[str]) -> dict:
    return {"label": label, "mark": mark, "lines": [x for x in lines if x]}


def answers(url: str, timeout: float = 3) -> bool:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"kbn-xsrf": "1"}), timeout=timeout) as r:
            return r.status < 400
    except Exception:  # noqa: BLE001 — refused, timeout, 5xx: all "not answering"
        return False


def endpoints(cfg: dict) -> list[dict]:
    """Every URL that should answer: the screen's browser tabs (their `check`, else the URL) and [health] endpoints."""
    out = [{"name": t["name"], "url": t.get("check") or t["url"]}
           for w in cfg["screen"]["windows"] if w.get("kind") == "browser" for t in w.get("tabs", [])]
    return out + list(cfg["health"]["endpoints"])


def os_health() -> dict | None:
    root = config.source_root()
    exe = str(root / "bin/os-health") if root else shutil.which("os-health")
    if not exe or not os.path.exists(exe):
        return None
    out = journal.run([exe], timeout=60)
    verdicts = [m.groups() for line in out.splitlines() if (m := VERDICT_RE.match(line.strip()))]
    if not verdicts:
        return None
    mark = "bad" if any(v == "CRIT" for v, _, _ in verdicts) else "warn" if any(v == "WARN" for v, _, _ in verdicts) else "ok"
    oks = sum(1 for v, _, _ in verdicts if v == "OK")
    lines = [f"{name}: {detail}" for v, name, detail in verdicts if v != "OK"]
    return row("os-health", mark, [f"{oks}/{len(verdicts)} ok" + (f" · {lines[0]}" if lines else ""), *lines[1:]])


def _show_blocks(text: str) -> list[dict[str, str]]:
    blocks, cur = [], {}
    for line in text.splitlines() + [""]:
        if not line.strip():
            if cur:
                blocks.append(cur)
            cur = {}
        elif "=" in line:
            k, _, v = line.partition("=")
            cur[k] = v
    return blocks


def services(cfg: dict) -> dict:
    failed = []
    for user in (False, True):
        out = journal.run(["systemctl", *(["--user"] if user else []), "list-units", "--failed", "--plain", "--no-legend"])
        failed += [("user " if user else "") + text.split()[0] for text in out.splitlines() if text.split()]
    enabled = [text.split()[0] for text in journal.run(["systemctl", "--user", "list-unit-files", "--state=enabled",
                                                        "--type=service", "--no-legend", "--plain"]).splitlines()
               if text.split() and "@" not in text.split()[0]]
    down = []
    if enabled:
        for b in _show_blocks(journal.run(["systemctl", "--user", "show", "-p", "Id,ActiveState,Result", *enabled])):
            # running, or ran and finished cleanly (a oneshot, or a job like the boot screen that exits when done)
            ok = b.get("ActiveState") in ("active", "activating", "reloading") or (
                b.get("ActiveState") == "inactive" and b.get("Result") == "success")
            if not ok and b.get("Id"):
                down.append(b["Id"].removesuffix(".service"))
    sysu = cfg["health"]["system_units"]
    sact = journal.run(["systemctl", "is-active", *sysu]).split() if sysu else []
    sdown = [u for u, a in zip(sysu, sact, strict=False) if a != "active"]
    line = f"user {len(enabled) - len(down)}/{len(enabled)} up" + (f" · down: {', '.join(down)}" if down else "")
    if sysu:
        line += f" · system {len(sysu) - len(sdown)}/{len(sysu)} up" + (f" · down: {', '.join(sdown)}" if sdown else "")
    mark = "bad" if failed else "warn" if down or sdown else "ok"
    return row("services", mark, [line, f"failed: {', '.join(failed)}" if failed else ""])


def containers() -> dict | None:
    tool = "podman" if shutil.which("podman") else "docker" if shutil.which("docker") else ""
    if not tool:
        return None
    ps = journal.run([tool, "ps", "-a", "--format", "{{.Names}}\t{{.Status}}\t{{.State}}"], timeout=30)
    rows = [text.split("\t") for text in ps.splitlines() if text.count("\t") >= 2]
    if not rows:
        return row("containers", "ok", ["none"])
    fmt = "{{.Name}}|{{.HostConfig.RestartPolicy.Name}}|{{.RestartCount}}|" + ("{{.State.StoppedByUser}}" if tool == "podman" else "")
    insp = {}
    for text in journal.run([tool, "inspect", "--format", fmt, *[r[0] for r in rows]], timeout=60).splitlines():
        name, policy, restarts, by_user = (text.split("|") + ["", "", "0", ""])[:4]
        insp[name.lstrip("/")] = (policy, int(restarts) if restarts.isdigit() else 0, by_user == "true")
    running = [r for r in rows if r[2].lower() == "running"]
    names_up = {r[0] for r in running}
    unhealthy = [r[0] for r in running if "unhealthy" in r[1]]
    starting = [r[0] for r in running if "starting" in r[1]]
    healthy = sum(1 for r in running if "(healthy)" in r[1])
    should = [n for n, (pol, _, by_user) in insp.items()
              if pol in ("always", "unless-stopped") and not by_user and n not in names_up]
    restarted = [f"{n} ×{rc}" for n, (_, rc, _) in insp.items() if rc and n in names_up]
    mark = "bad" if unhealthy or should else "warn" if starting or restarted else "ok"
    return row("containers", mark, [f"{len(running)} running ({healthy} healthy by healthcheck)",
                                    f"unhealthy: {', '.join(unhealthy)}" if unhealthy else "",
                                    f"still starting: {', '.join(starting)}" if starting else "",
                                    f"should be running but aren't: {', '.join(should)}" if should else "",
                                    f"restarted since start: {', '.join(restarted)}" if restarted else ""])


def endpoint_row(cfg: dict) -> dict | None:
    eps = endpoints(cfg)
    if not eps:
        return None
    down = [e["name"] for e in eps if not answers(e["url"])]
    return row("endpoints", "warn" if down else "ok",
               [f"{len(eps) - len(down)}/{len(eps)} answering" + (f" · not answering: {', '.join(down)}" if down else "")])


def devices(cfg: dict) -> dict | None:
    marks = []
    for item in cfg["expect"]["paths"]:
        path, label = (item, item) if isinstance(item, str) else (item["path"], item.get("label", item["path"]))
        marks.append((bool(glob.glob(path)), label))
    if cfg["expect"]["usb"]:
        usb = usb_present()
        marks += [(item["id"].lower() in usb, item.get("label", item["id"])) for item in cfg["expect"]["usb"]]
    if not marks:
        return None
    text = [f"{'✓' if ok else '✗'} {label}" for ok, label in marks]
    return row("devices", "ok" if all(ok for ok, _ in marks) else "bad", ["  ".join(text[i:i + 2]) for i in range(0, len(text), 2)])


def storage(cfg: dict) -> dict:
    parts, mark = [], "ok"
    for m in dict.fromkeys(["/", "/home", *cfg["expect"]["mounts"]]):
        if not os.path.ismount(m):
            if m in cfg["expect"]["mounts"]:
                parts.append(f"{m} NOT MOUNTED")
                mark = "bad"
            continue
        u = shutil.disk_usage(m)
        pct = u.used / max(1, u.used + u.free) * 100   # as df counts it
        parts.append(f"{m} {pct:.0f}%")
        if pct >= 90 and m != "/":   # an image-based root (SteamOS) sits at 80-90% by design
            mark = worse(mark, "warn")
    mem = dict(re.findall(r"^(\w+):\s+(\d+)", journal.read("/proc/meminfo"), re.M))
    if mem:
        parts.append(f"memory {int(mem.get('MemAvailable', 0)) / 1048576:.0f} of {int(mem.get('MemTotal', 1)) / 1048576:.0f} GB free")
    return row("storage", mark, [" · ".join(parts)])


def sensor(s: dict, chips: tuple[str, ...], labels: tuple[str, ...]) -> float | None:
    """The highest reading among these chips' labels (sensors -j)."""
    vals = []
    for chip, d in s.items():
        if chip.startswith(chips):
            for label, v in d.items():
                if isinstance(v, dict) and label.startswith(labels):
                    vals += [x for k, x in v.items() if k.endswith("_input") and isinstance(x, int | float)]
    return max(vals) if vals else None


def temps(cfg: dict) -> dict | None:
    if not shutil.which("sensors"):
        return None
    try:
        s = json.loads(journal.run(["sensors", "-j"]) or "{}")
    except json.JSONDecodeError:
        return None
    lim = cfg["health"]["temps"]
    read = {"cpu": sensor(s, ("k10temp", "coretemp", "zenpower"), ("Tctl", "Package", "Tdie")),
            "gpu": sensor(s, ("amdgpu", "nouveau", "nvidia"), ("junction", "edge", "temp1")),
            "nvme": sensor(s, ("nvme",), ("Composite",))}
    got = {k: v for k, v in read.items() if v is not None}
    if not got:
        return None
    hot = [k for k, v in got.items() if v >= lim.get(k, 1000)]
    return row("temps", "bad" if hot else "ok", [" · ".join(f"{k.upper() if k != 'nvme' else 'NVMe'} {v:.0f} °C"
                                                          for k, v in got.items())])


def alerts(cfg: dict, boot_time: float) -> dict | None:
    db = cfg["health"]["alerts_db"]
    if not db:
        return None
    path = config.expand(db)
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=5)
        rows = con.execute("SELECT severity, title FROM alerts WHERE ts >= ? AND severity IN ('warn','high','critical') "
                           "ORDER BY rowid", (boot_time,)).fetchall()
        con.close()
    except sqlite3.Error as e:
        return row("alerts", "warn", [f"{path.name} unreadable: {e}"])
    by = {sev: [t for s_, t in rows if s_ == sev] for sev in ("critical", "high", "warn")}
    head = ", ".join(f"{len(v)} {k}" for k, v in by.items() if v) or "none at warn or worse"
    mark = "bad" if by["critical"] else "warn" if by["high"] else "ok"
    return row("alerts", mark, [f"since boot: {head}", *[f"  {t[:110]}" for t in (by["critical"] + by["high"])[:4]]])


def health(cfg: dict, boot_time: float) -> list[dict]:
    rows = [os_health(), services(cfg), containers(), endpoint_row(cfg), devices(cfg), storage(cfg), temps(cfg),
            alerts(cfg, boot_time)]
    return [r for r in rows if r]
