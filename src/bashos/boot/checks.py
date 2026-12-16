"""The checks a capture makes. Each takes the boot's journal entries (journal.parse_entry) and the settings, and
returns findings: {severity, rule, title, detail}. What is normal for one machine is in its settings, not here."""

from __future__ import annotations

import glob
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from statistics import median

from . import journal, rank
from .journal import ago, fmt_s

KEEP_LISTS_STOCK = "/usr/lib/rauc/atomic-update-keep.conf"
KEEP_LISTS_LOCAL = "/etc/atomic-update.conf.d/*.conf"
ETC_UPPER, ETC_PREVIOUS = Path("/var/lib/overlays/etc/upper"), Path("/etc/previous")
# the guard's refusal as dmesg shows it; journal.parse_entry puts back the tag journald splits off. Module names
# as os/install/system.sh accepts them, so the colon after the name stays out.
GUARD_RE = re.compile(r"bashos-firmware-guard: not loading ([A-Za-z0-9_-]+)")


def finding(severity: str, rule: str, title: str, detail: str = "") -> dict:
    return {"severity": severity, "rule": rule, "title": title, "detail": detail}


def norm(msg: str) -> str:
    """An error line without its numbers, ids and addresses, to group repeats and spot new patterns."""
    msg = re.sub(r"[0-9a-f]{8}-[0-9a-f-]{27}", "<id>", msg)
    msg = re.sub(r"\b0x[0-9a-fA-F]+\b|\b[0-9a-f]{12,}\b", "<hex>", msg)
    msg = re.sub(r"\d+", "#", msg)
    return re.sub(r"\s+", " ", msg).strip()[:150]


def glob_re(pattern: str) -> re.Pattern | None:
    """SteamOS's keep-list syntax: '*' matches within one path part, '**' across parts."""
    p = pattern.strip()
    if not p or p.startswith("#"):
        return None
    out, i = "", 0
    while i < len(p):
        if p.startswith("**", i):
            out, i = out + ".*", i + 2
        elif p[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif p[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(p[i]), i + 1
    return re.compile(f"^{out}$")


def source_name(ident: str, unit: str) -> str:
    """A log source, with the unit behind it when the name alone is generic (every Flatpak app logs as "flatpak")."""
    unit = re.sub(r"^app-(?:flatpak-)?(.+?)(?:-\d+|@[0-9a-f]+)?\.scope$", r"\1", unit)
    if unit and unit != f"{ident}.service" and not unit.startswith(("user@", "session-", "init.scope")):
        return f"{ident} ({unit})"
    return ident


# ---- timing ------------------------------------------------------------------------------------------------------


def check_timing(t: dict, hist: list[dict], th: dict, entries: list[dict]) -> tuple[list[dict], dict, list]:
    out, usual = [], {}
    recent = [h["timing"] for h in hist[-10:] if h.get("timing")]
    for k in ("firmware", "kernel", "userspace", "total", "desktop_ready"):
        vals = [r[k] for r in recent if r.get(k)]
        usual[k] = median(vals) if vals else None
    # gaps in the kernel log before userspace: where the kernel phase went
    kern = [e for e in entries if e["kernel"] and e["t"] <= (t.get("kernel") or 0) + 1]
    gaps = sorted(((b["t"] - a["t"], a, b) for a, b in zip(kern, kern[1:], strict=False) if b["t"] - a["t"] >= th["gap_s"]),
                  key=lambda g: -g[0])
    if t.get("kernel") and t["kernel"] > th["kernel_s"]:
        ev = "; ".join(f"{g:.1f} s before `{b['msg'][:90]}`" for g, _, b in gaps[:3])
        out.append(finding("high", "slow-kernel", f"Kernel phase took {fmt_s(t['kernel'])}"
                           + (f" (usual {fmt_s(usual['kernel'])})" if usual.get("kernel") else ""),
                           f"Biggest gaps in the early kernel log: {ev}" if ev else ""))
    if t.get("userspace") and t["userspace"] > th["userspace_s"]:
        out.append(finding("warn", "slow-userspace", f"System services took {fmt_s(t['userspace'])} to start",
                           "See units.txt (blame, critical chain)."))
    if t.get("userspace") is None:
        out.append(finding("warn", "boot-unfinished", "The system manager hasn't finished booting (jobs still queued)",
                           "`systemctl list-jobs` shows what it waits for."))
    if t.get("firmware") and t["firmware"] > th["firmware_s"]:
        out.append(finding("info", "slow-firmware", f"Firmware/POST took {fmt_s(t['firmware'])}",
                           "Usual after a cold start with memory retraining, a BIOS change or a CMOS reset."))
    if t.get("desktop_ready") and t.get("system_ready") and t["desktop_ready"] - t["system_ready"] > th["desktop_lag_s"]:
        out.append(finding("warn", "slow-desktop",
                           f"Desktop session ready {fmt_s(t['desktop_ready'] - t['system_ready'])} after the system finished",
                           "graphical-session.target came late; see the user blame in units.txt."))
    if usual.get("total") and t["total"] > usual["total"] * th["regression_factor"] \
            and t["total"] - usual["total"] > th["regression_min_s"]:
        out.append(finding("warn", "boot-regression", f"Boot took {fmt_s(t['total'])}, usual {fmt_s(usual['total'])}"))
    return out, usual, gaps


# ---- the kernel log ------------------------------------------------------------------------------------------------


def check_kernel(entries: list[dict], cfg: dict) -> list[dict]:
    out, th = [], cfg["thresholds"]
    kern = [e for e in entries if e["kernel"]]
    fw: dict[str, int] = {}
    for e in kern:
        m = re.search(r"Direct firmware load for (\S+) failed|Unable to load firmware (\S+)|firmware: failed to load (\S+)",
                      e["msg"])
        if m:
            name = next(g for g in m.groups() if g)
            fw[name] = fw.get(name, 0) + 1
    missing = {k: v for k, v in fw.items() if k not in cfg["ignore"]["firmware"]}
    if missing:
        path = journal.read("/sys/module/firmware_class/parameters/path").strip() or "(not set)"
        out.append(finding("high", "firmware-missing", f"Firmware not found: {', '.join(sorted(missing))}",
                           f"Load attempts: {', '.join(f'{k} ×{v}' for k, v in sorted(missing.items()))}. "
                           f"Extra firmware search path: {path}."))
    held = sorted({m.group(1) for e in kern if (m := GUARD_RE.search(e["msg"]))})
    if held:
        line = next(e["msg"] for e in kern if GUARD_RE.search(e["msg"]))
        out.append(finding("high", "firmware-guard", f"Not loaded for missing firmware: {', '.join(held)}", line[:300]))
    enum: dict[str, int] = {}
    resets: dict[str, int] = {}
    for e in kern:
        m = re.search(r"usb (\S+): (device descriptor read|device not accepting address|Device not responding)"
                      r"|(usb\d+-port\d+): unable to enumerate", e["msg"])
        if m:
            dev = m.group(1) or re.sub(r"usb(\d+)-port(\d+)", r"\1-\2", m.group(3))
            enum[dev] = enum.get(dev, 0) + 1
        m = re.search(r"usb (\S+): reset \S+ USB device", e["msg"])
        if m:
            resets[m.group(1)] = resets.get(m.group(1), 0) + 1
    for dev, n in sorted(enum.items()):
        out.append(finding("warn", "usb-enumeration", f"USB device at {dev} failed to enumerate ({n} errors)",
                           "A device that stops answering on USB, often a built-in one after a firmware retry "
                           "loop, needs standby power cut to recover."))
    for dev, n in sorted(resets.items()):
        if n >= th["usb_resets"]:
            out.append(finding("high", "usb-reset-loop", f"USB device {dev} was reset {n} times",
                               "A driver retrying setup in a loop; often missing firmware."))
    gpu = [e for e in kern if re.search(r"amdgpu.*(page fault|ring \S+ timeout|GPU reset|PROTECTION_FAULT)", e["msg"])]
    if gpu:
        out.append(finding("high", "gpu-fault", f"GPU faults in the kernel log ({len(gpu)} lines)", gpu[0]["msg"][:200]))
    return out


# ---- the journal ----------------------------------------------------------------------------------------------------


def check_journal(entries: list[dict], cfg: dict, hist: list[dict]) -> tuple[list[dict], dict, dict]:
    out, th = [], cfg["thresholds"]
    cyc = sorted({e["msg"] for e in entries if re.search(r"Found ordering cycle|deleted to break ordering cycle", e["msg"])})
    if cyc:
        jobs = sorted({m.group(1) for c in cyc if (m := re.search(r"Job (\S+) deleted", c))})
        out.append(finding("high", "ordering-cycle", "systemd dropped jobs to break ordering cycles: "
                           + (", ".join(jobs) or "see detail"), " | ".join(cyc[:4])[:600]))
    # local units skipped by a condition: a unit of ours that silently did nothing
    skipped: dict[tuple[str, bool], str] = {}
    for e in entries:
        m = re.search(r"skipped, unmet condition check (\S+)|Condition check resulted in .* being skipped", e["msg"])
        if m and (e["unit"] or e["user_unit"]):
            skipped[(e["unit"] or e["user_unit"], bool(e["user_unit"]))] = m.group(1) or "condition"
    home = str(Path.home())
    for (unit, user), cond in sorted(skipped.items()):
        p = journal.show(["FragmentPath", "SourcePath", "Description"], unit, user=user)
        src = str(p.get("SourcePath") or p.get("FragmentPath") or "")
        if src.startswith(("/etc/systemd/", f"{home}/.config/systemd/", f"{home}/.config/containers/systemd/")):
            out.append(finding("warn", "unit-skipped", f"{'User' if user else 'System'} unit {unit} skipped: {cond}",
                               f"{p.get('Description', '')} ({src})"))
    # error lines grouped by pattern; container stderr only when it reads like an error
    errs: dict[str, int] = {}
    ign = [re.compile(r) for r in cfg["ignore"]["errors"]]
    for e in entries:
        if e["prio"] > 3 or not e["msg"].strip():
            continue
        if e["container"] and (not re.search(r"(?i)\b(error|fatal|panic|exception|failed|denied)\b", e["msg"])
                               or re.search(r"(?i)level=(info|debug|warn)|\[(INFO|DEBUG|WARN)\b|\bINFO\b", e["msg"])):
            continue
        if any(r.search(e["msg"]) for r in ign):
            continue
        fp = f"{e['ident']}: {norm(e['msg'])}"
        errs[fp] = errs.get(fp, 0) + 1
    seen: set[str] = set()
    for h in hist[-5:]:
        seen.update(h.get("error_patterns", []))
    new = [fp for fp in errs if fp not in seen] if hist else []
    if new:
        out.append(finding("warn" if len(hist) >= 3 else "info", "new-errors",
                           f"{len(new)} error pattern(s) not seen in the last {min(len(hist), 5)} boots",
                           " | ".join(new[:5])[:600]))
    # steady log volume after the boot burst (minute 2 on), per source: what pushes older boots out of the journal
    per_min: dict[str, dict[int, int]] = {}
    last_min = int(entries[-1]["t"] // 60) if entries else 0
    for e in entries:
        if e["t"] >= 120:
            m = per_min.setdefault(e["ident"], {})
            m[int(e["t"] // 60)] = m.get(int(e["t"] // 60), 0) + 1
    minutes = range(2, last_min)          # whole minutes only
    floods: dict[str, int] = {}
    if len(minutes) >= 2:
        for ident, m in per_min.items():
            rate = median(m.get(i, 0) for i in minutes)
            if rate >= 20:
                floods[ident] = int(rate)
    for ident, n in sorted(floods.items(), key=lambda x: -x[1]):
        if n > th["flood_per_min"]:
            last = next((e for e in reversed(entries) if e["ident"] == ident and e["msg"]), None)
            sample, unit = (last["msg"], last["src_unit"]) if last else ("", "")
            out.append(finding("warn", "journal-flood", f"{source_name(ident, unit)} logs ~{n} lines a minute, steadily",
                               f"Steady volume pushes older boots out of the journal. Latest line: {sample[:160]}"))
    return out, errs, floods


def check_journal_reach(cfg: dict, oldest: float | None) -> list[dict]:
    """A journal that reaches back only hours loses boots before anyone reads them (unless an archiver keeps them)."""
    state = cfg["archive"]["state"]
    if state and os.path.exists(os.path.expanduser(state)):
        return []   # the archive keeps everything; check_archive reports its health instead
    if oldest and time.time() - oldest < cfg["thresholds"]["journal_min_h"] * 3600:
        usage = journal.run(["journalctl", "--disk-usage"]).strip()
        return [finding("warn", "journal-short", f"The system journal reaches back only {ago(time.time() - oldest)}",
                        f"{usage} Raise SystemMaxUse (journald.conf.d) or cut the noisiest sources.")]
    return []


FAIL_RE = re.compile(r"(?i)\b(fail(s|ed|ure|ing)?|errors?|unavailable|unreachable|not reachable|cannot|can't|could not"
                     r"|couldn't|unable|lost|timed? ?out|refused|retry(ing)?|reconnect(ing)?|stopped replying|not responding"
                     r"|giving up|gave up|disconnected|unhealthy|no route)\b")
QUIET_RE = re.compile(r"(?i)level=(info|debug)\b|\[(INFO|DEBUG) *\]|^\S* *INFO\b")
RESTART_RE = re.compile(r"Scheduled restart job, restart counter is at (\d+)")


def check_loops(entries: list[dict], cfg: dict) -> tuple[list[dict], list[dict]]:
    """Failures a service keeps retrying: the same line over and over, at any priority (a retry loop logged at info
    level never reaches the error list), and units systemd keeps restarting. Kernel loops are check_kernel's."""
    th, out = cfg["thresholds"], []
    ign = [re.compile(r) for r in cfg["ignore"]["loops"]]
    restarts: dict[tuple[str, bool], int] = {}   # every automatic restart (the counter resets after a give-up)
    gave_up: dict[str, int] = {}
    for e in entries:
        unit = e["unit"] or e["user_unit"]
        if unit and RESTART_RE.search(e["msg"]):
            restarts[(unit, bool(e["user_unit"]))] = restarts.get((unit, bool(e["user_unit"])), 0) + 1
        elif unit and "Start request repeated too quickly" in e["msg"]:
            gave_up[unit] = gave_up.get(unit, 0) + 1
    restarting = {u for (u, _), n in restarts.items() if n >= th["unit_restarts"]}
    for (unit, user), n in sorted(restarts.items(), key=lambda x: -x[1]):
        if n >= th["unit_restarts"]:
            own = [e["msg"] for e in entries if e["src_unit"] == unit and e["msg"].strip()]
            last = next((m for m in reversed(own) if FAIL_RE.search(m) and not QUIET_RE.search(m)), own[-1] if own else "")
            g = gave_up.get(unit, 0)
            out.append(finding("warn", "restart-loop", f"{'User' if user else 'System'} unit {unit} restarted {n} times"
                               + (f", systemd gave up {g} time(s)" if g else ""),
                               f"Its last failure line: {last[:200]}" if last else "No output of its own."))
    end = entries[-1]["t"] if entries else 0
    groups: dict[tuple[str, str], list[dict]] = {}
    for e in entries:
        if e["kernel"] or not FAIL_RE.search(e["msg"]) or QUIET_RE.search(e["msg"]):
            continue
        if e["src_unit"] in restarting or (e["ident"] == "systemd" and (e["unit"] or e["user_unit"]) in restarting):
            continue   # the restart-loop finding already covers that unit, its own lines and systemd's about it
        if any(r.search(f"{e['ident']}: {e['msg']}") for r in ign):
            continue
        groups.setdefault((e["ident"], norm(e["msg"])), []).append(e)
    loops = []
    for (ident, pattern), es in groups.items():
        times = [e["t"] for e in es]
        span = times[-1] - times[0]
        every = median(b - a for a, b in zip(times, times[1:], strict=False)) if len(times) > 1 else 0
        if len(es) >= th["loop_repeats"] and span >= th["loop_span_s"] and end - times[-1] <= max(120, 3 * every):
            loops.append({"source": source_name(ident, es[-1]["src_unit"]), "pattern": pattern, "count": len(es), "every_s": round(every, 1),
                          "first_s": round(times[0], 1), "last_line": es[-1]["msg"][:300]})
    by_source: dict[str, list[dict]] = {}
    for lp in sorted(loops, key=lambda x: -x["count"]):
        by_source.setdefault(lp["source"], []).append(lp)
    for src, lps in by_source.items():
        top = lps[0]
        more = f" (and {len(lps) - 1} more repeating line(s) from it)" if len(lps) > 1 else ""
        out.append(finding("warn", "retry-loop",
                           f"{src} repeats the same failure "
                           + (f"every ~{top['every_s']:.0f} s" if top["every_s"] >= 1 else "in bursts")
                           + f" ({top['count']} times since {fmt_s(top['first_s'])} after kernel start, still going)",
                           f"{top['last_line'][:220]}{more}"))
    return out, loops


# ---- the machine as it is now -------------------------------------------------------------------------------------


def check_units(cfg: dict) -> list[dict]:
    out, ex = [], re.compile(cfg["ignore"]["units"])
    for user in (False, True):
        lst = journal.run(["systemctl", *(["--user"] if user else []), "list-units", "--failed", "--plain", "--no-legend"])
        for text in lst.splitlines():
            unit = text.split()[0] if text.split() else ""
            if unit and not ex.search(unit):
                p = journal.show(["Result", "Description"], unit, user=user)
                out.append(finding("high", "failed-unit", f"{'User' if user else 'System'} unit {unit} failed "
                                   f"({p.get('Result', '?')})", str(p.get("Description", ""))))
    return out


def usb_present() -> set[str]:
    """vendor:product of every USB device, from sysfs (no lsusb needed)."""
    out = set()
    for d in glob.glob("/sys/bus/usb/devices/*/idVendor"):
        base = os.path.dirname(d)
        out.add(f"{journal.read(d).strip()}:{journal.read(os.path.join(base, 'idProduct')).strip()}".lower())
    return out


def check_expected(cfg: dict, usb: set[str] | None = None) -> list[dict]:
    out = []
    for item in cfg["expect"]["paths"]:
        path, label = (item, item) if isinstance(item, str) else (item["path"], item.get("label", item["path"]))
        if not glob.glob(path):
            out.append(finding("high", "missing-device", f"Missing after boot: {label}", f"Nothing matches {path}")
                       | ({"hint": item["hint"]} if isinstance(item, dict) and item.get("hint") else {}))
    if cfg["expect"]["usb"]:
        usb = usb_present() if usb is None else usb
        for item in cfg["expect"]["usb"]:
            if item["id"].lower() not in usb:
                out.append(finding("high", "missing-device", f"Missing after boot: {item.get('label', item['id'])}",
                                   f"No USB device {item['id']}") | ({"hint": item["hint"]} if item.get("hint") else {}))
    mounts = journal.read("/proc/self/mounts")
    for path in cfg["expect"]["mounts"]:
        if not os.path.ismount(path):
            elsewhere = sorted({m.split()[1] for m in mounts.splitlines() if m.split()[1].startswith("/run/media/")})
            out.append(finding("high", "not-mounted", f"Not mounted: {path}",
                               f"Desktop automounts instead: {', '.join(elsewhere)}" if elsewhere else ""))
    return out


def check_previous(hist: list[dict], boots: list[dict], th: dict,
                   wtmp: tuple[bool | None, float | None, str]) -> tuple[list[dict], dict, str]:
    """How the previous boot ended, and whether rotation ate its start."""
    out, prev = [], {}
    pb = next((b for b in boots if b.get("index") == -1), None)
    clean, wtmp_start, rows = wtmp
    tail = journal.run(["journalctl", "-b", "-1", "-n", "300", "--no-pager", "-o", "short-iso"]) if pb else ""
    if not pb:
        return out, prev, rows
    first, last = pb["first_entry"] / 1e6, pb["last_entry"] / 1e6
    known = next((h for h in reversed(hist) if h.get("boot_id") == pb["boot_id"]), None)
    start = known["boot_time"] if known else wtmp_start
    prev = {"boot_id": pb["boot_id"], "start": start, "journal_first": first, "end": last, "clean": clean,
            "captured": bool(known)}
    span = f"{datetime.fromtimestamp(start or first):%m-%d %H:%M} – {datetime.fromtimestamp(last):%m-%d %H:%M}"
    if clean is False:
        marks = re.search(r"Journal stopped|Reached target .*(Shutdown|Power-Off|Reboot)|System is (rebooting|powering)",
                          tail)
        out.append(finding("warn", "unclean-shutdown", f"The previous boot ({span}) ended without a clean shutdown",
                           f"wtmp has no shutdown record; last journal entry {datetime.fromtimestamp(last):%H:%M:%S}"
                           + ("" if marks else ", with no shutdown messages before it")
                           + ". A hang, crash, reset button or power loss. Its last lines: previous-end.txt."))
    if start and first - start > 600:
        out.append(finding("warn", "journal-rotated",
                           f"The journal lost the first {ago(first - start)} of the previous boot to rotation",
                           "Its start is in that boot's capture." if known else "That boot wasn't captured."))
    return out, prev, rows + "\n\n" + tail


def check_archive(boots: list[dict], cfg: dict) -> list[dict]:
    """A journal archiver ([archive] state): stale while the machine ran, or entries lost."""
    path = cfg["archive"]["state"]
    if not path:
        return []
    try:
        a = json.loads(journal.read(os.path.expanduser(path)) or "{}")
    except json.JSONDecodeError:
        return []
    if not a:
        return []
    out = []
    pb = next((b for b in boots if b.get("index") == -1), None)
    last_ok = a.get("last_ok") or 0
    if pb and pb["last_entry"] / 1e6 - last_ok > 3 * 3600:
        out.append(finding("high", "journal-archive-stale",
                           f"The journal archive stopped {ago(pb['last_entry'] / 1e6 - last_ok)} before the previous boot ended",
                           f"Last error: {a.get('last_error') or 'none'}."))
    short = sum(max(0, g["missing"] - a.get("baseline_missing", {}).get(sid, 0))
                for sid, g in a.get("completeness", {}).items())
    if short > 0:
        out.append(finding("high", "journal-lost", f"{short} journal entries missing from the archive and local journal"))
    return out


def check_os(info: dict, hist: list[dict]) -> list[dict]:
    last = next((h for h in reversed(hist) if h.get("boot_id") != info["boot_id"]), None)
    if not last:
        return []
    out = []
    if (last.get("build"), last.get("kernel")) != (info["build"], info["kernel"]):
        out.append(finding("info", "os-updated", f"{info.get('os_id', 'OS')} {last.get('os')} ({last.get('build')}) → "
                           f"{info['os']} ({info['build']}), kernel {last.get('kernel')} → {info['kernel']}"))
    if last.get("bios") and last["bios"] != info["bios"]:
        out.append(finding("info", "bios-changed", f"BIOS {last['bios']} → {info['bios']}"))
    return out


def _walk(root: Path):
    for dirpath, dirs, files in os.walk(root, onerror=lambda e: None):
        for name in files + [d for d in dirs if os.path.islink(os.path.join(dirpath, d))]:
            yield Path(dirpath, name)


def check_etc(cfg: dict, state: dict, os_id: str) -> tuple[list[dict], dict]:
    """SteamOS only: /etc files the last update dropped (still only in /etc/previous), and /etc changes the next
    update will drop because no keep-list covers them."""
    out, data = [], {"dropped": [], "unprotected": []}
    if os_id != "steamos":
        return out, data
    ign = [r for p in cfg["ignore"]["etc"] if (r := glob_re(p))]
    lists = [KEEP_LISTS_STOCK, *sorted(glob.glob(KEEP_LISTS_LOCAL))]
    keep = [r for f in lists for p in journal.read(f).splitlines() if (r := glob_re(p))]
    if ETC_PREVIOUS.is_dir():
        for f in _walk(ETC_PREVIOUS):
            etc = "/etc/" + str(f.relative_to(ETC_PREVIOUS))
            if not os.path.lexists(etc) and not any(r.match(etc) for r in ign):
                data["dropped"].append(etc)
    if ETC_UPPER.is_dir():
        for f in _walk(ETC_UPPER):
            rel = str(f.relative_to(ETC_UPPER))
            if rel.startswith("previous/"):
                continue
            try:
                if not (f.is_symlink() or f.is_file()):   # overlay whiteouts are character devices
                    continue
            except OSError:
                continue
            etc = "/etc/" + rel
            if not any(r.match(etc) for r in keep) and not any(r.match(etc) for r in ign):
                data["unprotected"].append(etc)
    readme = ETC_PREVIOUS / "README"
    when = datetime.fromtimestamp(readme.stat().st_mtime).strftime("%Y-%m-%d %H:%M") if readme.exists() else "?"
    if data["dropped"]:
        new = [p for p in data["dropped"] if p not in state.get("etc_dropped_reported", [])]
        out.append(finding("high" if new else "info", "etc-dropped",
                           f"{len(data['dropped'])} /etc file(s) the last SteamOS update dropped are still missing",
                           f"Update staged {when}; copies in /etc/previous. {', '.join(data['dropped'][:12])}"))
    if data["unprotected"]:
        new = [p for p in data["unprotected"] if p not in state.get("etc_unprotected_reported", [])]
        out.append(finding("warn" if new else "info", "etc-unprotected",
                           f"{len(data['unprotected'])} /etc change(s) the next SteamOS update would drop",
                           "On no keep-list; add them to one in /etc/atomic-update.conf.d/. "
                           + ", ".join(data["unprotected"][:12])))
    return out, data


def check_coredumps(boot_time: float) -> list[dict]:
    dumps = journal.run(["coredumpctl", "list", f"--since=@{int(boot_time)}", "--no-legend", "--no-pager", "-q"]).strip()
    if not dumps:
        return []
    return [finding("warn", "coredumps", f"{len(dumps.splitlines())} crash dump(s) since boot", dumps.splitlines()[-1][:200])]


def worst(findings: list[dict]) -> str | None:
    return max((x["severity"] for x in findings), key=rank, default=None)
