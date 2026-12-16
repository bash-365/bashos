"""capture: once per boot, a few minutes in. Saves the boot's start before journal rotation can drop it, checks it,
writes it up, and alerts once.

    ~/.local/share/bashos/boot/boots/<date>-<boot id>/
      report.md         read this first: findings, what to do, timing against recent boots, slowest units,
                        kernel-log gaps, error patterns (new ones marked), how the previous boot ended
      summary.json      the same as data; one line per boot also goes to ../history.jsonl
      journal.txt.xz    the whole journal from power-on to the capture, kernel lines at their true time
      kernel.txt.xz     the kernel part of that
      previous-end.txt  the last lines of the previous boot, and what wtmp says about how it ended
      units.txt         blame and critical chain, system and user;  boot.svg  systemd-analyze plot
      startup.md        what starts at boot, as it was this boot (bashos boot doc)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

from . import SEV, checks, config, inventory, journal, rank
from .report import hints_for, report


def boots_dir() -> Path:
    return config.data_dir() / "boots"


def boot_dirs() -> list[Path]:
    return sorted((d for d in boots_dir().glob("*-*") if d.is_dir()), reverse=True)


def pick(arg: str | None) -> Path | None:
    """A capture: the latest, N boots back (0 = latest), or by boot id prefix."""
    dirs = [d for d in boot_dirs() if (d / "summary.json").exists()]   # complete ones: a crash can leave a stub
    if not dirs:
        return None
    if arg is None:
        return dirs[0]
    if arg.isdigit():
        return dirs[int(arg)] if int(arg) < len(dirs) else None
    return next((d for d in dirs if d.name.split("-")[-1].startswith(arg[:8])), None)


def this_boot(boot_id: str) -> Path | None:
    """This boot's capture, once it is complete."""
    return next((d for d in boot_dirs() if d.name.endswith(boot_id[:8]) and (d / "summary.json").exists()), None)


def history() -> list[dict]:
    return journal.load_jsonl(config.data_dir() / "history.jsonl")


def capture(force: bool = False, alert: bool = True, cfg: dict | None = None) -> int:
    cfg = cfg or config.load()
    info = journal.boot_info()
    th = cfg["thresholds"]
    boots_dir().mkdir(parents=True, exist_ok=True)
    stamp = datetime.fromtimestamp(info["boot_time"]).strftime("%Y%m%d-%H%M")
    d = boots_dir() / f"{stamp}-{info['boot_id'][:8]}"
    state_file = config.state_dir() / "state.json"
    state = journal.load_json(state_file)
    if (d / "summary.json").exists() and not force:
        print(f"this boot is already captured: {d} (--force to redo it)")
        return 0
    first_capture = info["boot_id"] not in state.get("alerted", [])
    d.mkdir(exist_ok=True)
    hist = [h for h in history() if h.get("boot_id") != info["boot_id"]]

    window = 60 * cfg["window_min"]
    until = min(time.time(), info["boot_time"] + window) if info["uptime"] > window else None
    entries = journal.journal("0", until)
    journal.save_xz(d / "journal.txt.xz", entries)
    journal.save_xz(d / "kernel.txt.xz", [e for e in entries if e["kernel"]])

    t = journal.timing()
    broken: list[dict] = []

    def check(fn, *args, empty=()):
        """One check. One that breaks on something unforeseen costs its own findings, never the capture: the rest
        still runs, summary.json is still written, and the boot screen still opens."""
        try:
            return fn(*args)
        except Exception as e:   # anything: the capture runs unattended, once per boot
            where = traceback.extract_tb(e.__traceback__)[-1]
            traceback.print_exc(file=sys.stderr)   # the whole trace, into the service's journal
            broken.append(checks.finding(
                "warn", "check-failed", f"The {fn.__name__.removeprefix('check_')} check failed: {type(e).__name__}",
                f"{str(e)[:200]} (at {Path(where.filename).name}:{where.lineno}). The report is missing what it "
                "would have found; journalctl --user -u bashos-boot-review -b has the trace."))
            return empty or []

    findings: list[dict] = []
    f, usual, gaps = check(checks.check_timing, t, hist, th, entries, empty=([], {}, []))
    findings += f
    findings += check(checks.check_kernel, entries, cfg)
    f, errs, floods = check(checks.check_journal, entries, cfg, hist, empty=([], {}, {}))
    findings += f
    findings += check(checks.check_journal_reach, cfg, journal.journal_oldest())
    f, loops = check(checks.check_loops, entries, cfg, empty=([], []))
    findings += f
    findings += check(checks.check_units, cfg)
    findings += check(checks.check_expected, cfg)
    boots = journal.list_boots()
    f, prev, prev_text = check(checks.check_previous, hist, boots, th, journal.wtmp_previous(), empty=([], {}, ""))
    findings += f
    findings += check(checks.check_archive, boots, cfg)
    (d / "previous-end.txt").write_text(prev_text)
    findings += check(checks.check_os, info, hist)
    f, etc = check(checks.check_etc, cfg, state, info["os_id"], empty=([], {"dropped": [], "unprotected": []}))
    findings += f
    findings += check(checks.check_coredumps, info["boot_time"])
    findings += broken
    findings.sort(key=lambda x: -rank(x["severity"]))

    sections = (("systemd-analyze", ["systemd-analyze"]),
                ("critical chain (system)", ["systemd-analyze", "critical-chain", "--no-pager"]),
                ("blame (system)", ["systemd-analyze", "blame", "--no-pager"]),
                ("blame (user)", ["systemd-analyze", "--user", "blame", "--no-pager"]),
                ("critical chain (user, graphical-session.target)",
                 ["systemd-analyze", "--user", "critical-chain", "graphical-session.target", "--no-pager"]))
    outputs = {title: journal.run(args, timeout=120) for title, args in sections}
    (d / "units.txt").write_text("\n\n".join(f"## {title}\n{text}" for title, text in outputs.items()))
    svg = journal.run(["systemd-analyze", "plot"], timeout=120)
    if svg.lstrip().startswith("<"):
        (d / "boot.svg").write_text(svg)
    (d / "startup.md").write_text(inventory.document(cfg))

    summary = {**info, "dir": str(d), "timing": t, "usual": usual, "findings": findings,
               "counts": {s: sum(1 for x in findings if x["severity"] == s) for s in SEV},
               "previous": prev, "etc": etc, "entries": len(entries), "floods": floods, "loops": loops,
               "error_patterns": sorted(errs), "error_counts": dict(sorted(errs.items(), key=lambda x: -x[1])[:60])}
    journal.save_json(d / "summary.json", summary)
    blame = (outputs["blame (system)"], outputs["blame (user)"])
    (d / "report.md").write_text(report(summary, gaps, errs, hist, blame, cfg["hints"]))
    hist.append({k: v for k, v in summary.items() if k not in ("error_counts", "etc", "findings")}
                | {"findings": [{k: x[k] for k in ("severity", "rule", "title")} for x in findings]})
    lines = "".join(json.dumps(h, default=str) + "\n" for h in sorted(hist, key=lambda h: h["boot_time"]))
    tmp = config.data_dir() / "history.tmp"
    tmp.write_text(lines)
    tmp.replace(config.data_dir() / "history.jsonl")
    latest = config.data_dir() / "latest"
    if latest.is_symlink() or latest.exists():
        latest.unlink()
    latest.symlink_to(d.relative_to(config.data_dir()))
    if cfg["keep_boots"]:
        for old in boot_dirs()[cfg["keep_boots"]:]:
            shutil.rmtree(old, ignore_errors=True)

    sent = ""
    if alert and (first_capture or force) and rank(checks.worst(findings)) >= rank(cfg["alert"]["min"]):
        sent = send_alert(summary, d, cfg)
        state.setdefault("alerted", []).append(info["boot_id"])
        state["alerted"] = state["alerted"][-50:]
    if alert:   # test runs (--no-alert) leave "already reported" alone, so the real run still alerts on news
        state["etc_dropped_reported"] = etc["dropped"]
        state["etc_unprotected_reported"] = etc["unprotected"]
    journal.save_json(state_file, state)
    c = summary["counts"]
    print(f"captured {d}: {len(entries)} journal lines, {c['high'] + c['critical']} high, {c['warn']} warn, "
          f"{c['info']} info{sent}")
    return 0


def alert_payload(summary: dict, d: Path, cfg: dict) -> dict:
    bad = [x for x in summary["findings"] if rank(x["severity"]) >= rank(cfg["alert"]["min"])]
    sev = checks.worst(bad) or "info"
    when = datetime.fromtimestamp(summary["boot_time"])
    title = f"Boot {when:%m-%d %H:%M}: " + "; ".join(x["title"] for x in bad[:3])
    body = "\n".join(f"{x['severity'].upper()}: {x['title']}" for x in bad)
    todo = hints_for(bad, cfg["hints"])
    if todo:
        body += "\n" + "\n".join(f"→ {h}" for h in todo[:3])
    body += f"\nReport: bashos boot show ({d / 'report.md'})"
    return {"severity": sev, "title": title, "body": body, "report": str(d / "report.md"),
            "boot_id": summary["boot_id"], "findings": bad}


def send_alert(summary: dict, d: Path, cfg: dict) -> str:
    """The desktop (at [alert] desktop and worse) and [alert] command, which gets the payload as JSON on stdin and
    the essentials in its environment. A delivery problem never costs the capture."""
    a = alert_payload(summary, d, cfg)
    done = []
    desktop = cfg["alert"]["desktop"]   # a severity, or "off" when something else already pops it up
    if desktop in SEV and rank(a["severity"]) >= rank(desktop):
        if notify(a["title"], a["body"], critical=a["severity"] == "critical"):
            done.append("desktop")
    cmd = [os.path.expanduser(c) for c in cfg["alert"]["command"]]
    if cmd:
        env = dict(os.environ, BASHOS_BOOT_SEVERITY=a["severity"], BASHOS_BOOT_TITLE=a["title"],
                   BASHOS_BOOT_REPORT=a["report"], BASHOS_BOOT_ID=a["boot_id"])
        try:
            r = subprocess.run(cmd, input=json.dumps(a, default=str), text=True, capture_output=True, timeout=60,
                               env=env)
            done.append("command" if r.returncode == 0 else f"command failed ({r.returncode}: {r.stderr.strip()[:120]})")
        except (OSError, subprocess.TimeoutExpired) as e:
            done.append(f"command failed ({type(e).__name__})")
    return f"; alert {a['severity']}: {', '.join(done) or 'nowhere to send it'}"


def notify(title: str, body: str, critical: bool = False) -> bool:
    """A freedesktop notification through gdbus; False when there is no session bus or notification daemon."""
    if not shutil.which("gdbus"):
        return False
    urgency = "byte 2" if critical else "byte 1"
    return journal.call(["gdbus", "call", "--session", "--dest", "org.freedesktop.Notifications",
                         "--object-path", "/org/freedesktop/Notifications",
                         "--method", "org.freedesktop.Notifications.Notify", "bashos boot", "0", "dialog-warning",
                         title[:200], body[:1500], "[]", f"{{'urgency': <{urgency}>}}", "0"], timeout=10) == 0
