"""`bashos boot summary`: one screen for a boot. BOOT (power-on to desktop, each phase), FINDINGS (the capture's),
HEALTH NOW (checked as it renders), OPENED (what the boot screen put up), NEXT (what to do about the findings)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from . import config, journal
from .capture import pick, this_boot
from .health import health
from .report import hints_for

COLORS = {"red": "\033[1;31m", "yellow": "\033[33m", "green": "\033[32m", "dim": "\033[2m", "bold": "\033[1m",
          "cyan": "\033[36m", "off": "\033[0m"}
SEVC = {"critical": "red", "high": "red", "warn": "yellow", "info": "dim"}


def palette(color: bool) -> dict[str, str]:
    return COLORS if color else {k: "" for k in COLORS}


def render(d: Path | None, live: bool, cfg: dict, color: bool, width: int | None = None,
           rows: list[dict] | None = None) -> str:
    """The screen. `rows` (health rows) is for tests; live renders check the machine now."""
    C = palette(color)
    mark = {"ok": f"{C['green']}✓{C['off']}", "warn": f"{C['yellow']}!{C['off']}", "bad": f"{C['red']}✗{C['off']}"}
    info = journal.boot_info()
    s = journal.load_json(d / "summary.json") if d else None
    width = min(width or shutil.get_terminal_size((120, 40)).columns, 160)
    rule = C["dim"] + "─" * width + C["off"]
    host = (s or info).get("hostname") or os.uname().nodename
    L = []
    if s:
        c = s["counts"]
        hi, wa = c.get("high", 0) + c.get("critical", 0), c.get("warn", 0)
        verdict = (f"{C['red']}{hi} HIGH{C['off']}  " if hi else "") + (f"{C['yellow']}{wa} WARN{C['off']}" if wa else "")
        verdict = verdict or f"{C['green']}all clear{C['off']}"
        L.append(f"{C['bold']}{host} · boot {datetime.fromtimestamp(s['boot_time']):%a %d %b %H:%M}{C['off']} · "
                 f"{s.get('os_id', '')} {s['os']} · kernel {s['kernel'].split('-')[0]} · BIOS {s['bios'] or '?'}     {verdict}")
    else:
        L.append(f"{C['bold']}{host} · boot {datetime.fromtimestamp(info['boot_time']):%a %d %b %H:%M}{C['off']} · "
                 f"{C['yellow']}this boot isn't captured yet{C['off']} (bashos-boot-review.timer, a few minutes in)")
    L.append(rule)
    if s:
        t, u = s["timing"], s["usual"]

        def phase(k: str, label: str) -> str:
            v, us = t.get(k), u.get(k)
            slow = bool(v and ((us and v > us * 1.4 and v - us > 5) or (k == "kernel" and v > cfg["thresholds"]["kernel_s"])))
            return f"{label} {C['yellow'] if slow else ''}{journal.fmt_s(v)}{C['off'] if slow else ''}"
        to_desktop = (t.get("firmware") or 0) + (t.get("loader") or 0) + (t.get("desktop_ready") or t.get("system_ready") or 0)
        lag = (t.get("desktop_ready") or 0) - (t.get("system_ready") or 0)
        L.append(f"{C['cyan']}BOOT{C['off']}        power-on → desktop {journal.fmt_s(to_desktop)}   ("
                 + " · ".join([phase("firmware", "firmware"), phase("kernel", "kernel"), phase("userspace", "services")])
                 + (f" · desktop {journal.fmt_s(lag)} after)" if t.get("desktop_ready") else ")"))
        p = s.get("previous") or {}
        if p:
            how = {True: "clean shutdown", False: f"{C['yellow']}no clean shutdown{C['off']}", None: "end unknown"}[p.get("clean")]
            L.append(f"            previous boot ended {datetime.fromtimestamp(p['end']):%a %H:%M}, {how}"
                     + (f", ran {journal.ago(p['end'] - p['start'])}" if p.get("start") else ""))
        L.append("")
        fs = [x for x in s["findings"] if x["severity"] != "info"] or s["findings"]
        if not fs:
            L.append(f"{C['cyan']}FINDINGS{C['off']}    {C['green']}nothing to report{C['off']}")
        for i, x in enumerate(fs[:10]):
            col = C[SEVC.get(x["severity"], "dim")]
            L.append((f"{C['cyan']}FINDINGS{C['off']}    " if i == 0 else " " * 12)
                     + f"{col}{x['severity'].upper():<5}{C['off']} {x['title'][:width - 20]}")
        if len(fs) > 10:
            L.append(f"            … {len(fs) - 10} more: bashos boot show")
        L.append("")
    if live:
        L.append(f"{C['cyan']}HEALTH NOW{C['off']}  {C['dim']}checked {datetime.now():%H:%M:%S}, "
                 f"{journal.ago(time.time() - info['boot_time'])} after power-on{C['off']}")
        for r in rows if rows is not None else health(cfg, info["boot_time"]):
            for i, text in enumerate(r["lines"]):
                L.append((f"  {mark[r['mark']]} {r['label']:<11} " if i == 0 else " " * 16) + text[:width - 16])
        L.append("")
        st = journal.load_json(config.state_dir() / "screen.json")
        if st.get("boot_id") == info["boot_id"] and st.get("opened"):
            for i, o in enumerate(st["opened"].values()):
                L.append((f"{C['cyan']}OPENED{C['off']}      " if i == 0 else " " * 12) + o[:width - 14])
            L.append("")
    if s:
        todo = hints_for(s["findings"], cfg["hints"])
        for i, h in enumerate(todo):
            L.append((f"{C['cyan']}NEXT{C['off']}        " if i == 0 else " " * 12) + h)
        if todo:
            L.append("")
    L.append(rule)
    L.append(f"{C['dim']}full report: bashos boot show · every boot: bashos boot list · what starts at boot: "
             f"bashos boot doc{C['off']}")
    return "\n".join(L)


def show_report(path: Path) -> None:
    bat = shutil.which("bat") or str(config.home() / ".local/bin/bat")
    if os.path.exists(bat):
        subprocess.run([bat, "--language", "md", "--paging", "always", "--style", "plain", str(path)])
    else:
        subprocess.run(["less", "-R", str(path)])


def cmd_summary(arg: str | None, wait: bool, color: bool | None = None) -> int:
    cfg = config.load()
    info = journal.boot_info()
    d = pick(arg) if arg else this_boot(info["boot_id"])
    if arg and d is None:
        print("no such capture; bashos boot list shows them", file=sys.stderr)
        return 1
    live = arg is None or (d is not None and d.name.endswith(info["boot_id"][:8]))
    color = sys.stdout.isatty() if color is None else color
    print(render(d, live, cfg, color))
    if not wait:
        return 0
    C = palette(color)
    while True:
        try:
            k = input(f"\n{C['bold']}[Enter]{C['off']} full report   {C['bold']}[r]{C['off']} recheck   "
                      f"{C['bold']}[q]{C['off']} close  ").strip().lower()
        except EOFError:
            return 0
        if k == "q":
            return 0
        if k == "r":
            d = this_boot(info["boot_id"]) if arg is None else d
            print("\033[2J\033[H" + render(d, live, cfg, color))
        elif d and (d / "report.md").exists():
            show_report(d / "report.md")
        else:
            print("no capture of this boot yet")
