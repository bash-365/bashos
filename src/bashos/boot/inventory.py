"""`bashos boot doc`: what starts at boot on this machine, read off the machine, as Markdown.

Only what is local to the machine: units and drop-ins someone added under /etc and ~/.config, mounts, autologin,
linger, timers, Quadlets, containers that come back at boot, desktop autostart, and the boot screen. Stock units the
OS ships are not listed. Every capture keeps a copy (startup.md), so a startup change shows up as a diff between two
boots. `root` and `home` exist for tests.
"""

from __future__ import annotations

import glob
import os
import re
from datetime import datetime
from pathlib import Path

from . import config, journal

INSTALL_DIRS = (".wants", ".requires", ".upholds")


def parse_unit(text: str) -> dict[str, dict[str, list[str]]]:
    """A systemd unit (or Quadlet, or .desktop) file: section → key → every value it was given."""
    out: dict[str, dict[str, list[str]]] = {}
    section = ""
    for raw in text.splitlines():
        s = raw.strip()
        if not s or s.startswith(("#", ";")):
            continue
        if s.startswith("[") and s.endswith("]"):
            section = s[1:-1]
            out.setdefault(section, {})
        elif "=" in s and section:
            k, _, v = s.partition("=")
            out[section].setdefault(k.strip(), []).append(v.strip())
    return out


def first(u: dict, section: str, key: str, default: str = "") -> str:
    vals = u.get(section, {}).get(key) or []
    return vals[-1] if vals else default


def _cell(text: str, n: int = 90) -> str:
    text = text.replace("|", "/").replace("\n", " ")
    return text if len(text) <= n else text[: n - 1] + "…"


def wanted_by(unit_dir: Path) -> dict[str, list[str]]:
    """unit name → the targets (or units) whose .wants/.requires links name it."""
    out: dict[str, list[str]] = {}
    for d in sorted(unit_dir.glob("*")):
        if d.is_dir() and d.name.endswith(INSTALL_DIRS):
            for link in sorted(d.iterdir()):
                out.setdefault(link.name, []).append(d.name.rsplit(".", 1)[0])
    return out


def table(head: list[str], rows: list[list[str]]) -> list[str]:
    if not rows:
        return []
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(r) + " |" for r in rows), ""]


def system_section(root: Path) -> list[str]:
    L = ["## System (root)", ""]
    etc = root / "etc/systemd/system"
    links = wanted_by(etc) if etc.is_dir() else {}
    rows = []
    for f in sorted(etc.glob("*")) if etc.is_dir() else []:
        if f.is_file() and not f.is_symlink() and f.suffix in (".service", ".timer", ".mount", ".socket", ".path"):
            u = parse_unit(journal.read(f))
            rows.append([f"`{f.name}`", _cell(first(u, "Unit", "Description")),
                         ", ".join(links.get(f.name, [])) or "not enabled",
                         _cell(first(u, "Service", "ExecStart") or first(u, "Timer", "OnCalendar")
                               or first(u, "Mount", "What"), 60)])
    L += ["Units added under /etc/systemd/system:", ""] + (table(["Unit", "What", "Started by", "Runs"], rows)
                                                           or ["None.", ""])
    drop = sorted(glob.glob(str(root / "etc/systemd/system/*.d/*.conf")) + glob.glob(str(root / "etc/systemd/*.conf.d/*.conf")))
    if drop:
        L += ["Drop-ins changing stock units and managers:", ""]
        L += [f"- `{Path(p).relative_to(root)}`" for p in drop] + [""]
    fstab = [ln.split() for ln in journal.read(root / "etc/fstab").splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    rows = [[f"`{f[1]}`", _cell(f[0], 50), f[2], _cell(f[3], 60)] for f in fstab if len(f) >= 4]
    if rows:
        L += ["Mounts (/etc/fstab):", ""] + table(["Mount point", "Source", "Type", "Options"], rows)
    mods = sorted((root / "etc/modprobe.d").glob("*.conf")) if (root / "etc/modprobe.d").is_dir() else []
    if mods:
        L += ["Module settings (/etc/modprobe.d):", ""]
        for m in mods:
            lines = [ln for ln in journal.read(m).splitlines() if ln.strip() and not ln.startswith("#")]
            L.append(f"- `{m.name}`: " + "; ".join(_cell(ln, 70) for ln in lines[:3]))
        L.append("")
    login = []
    for f in sorted(glob.glob(str(root / "etc/sddm.conf.d/*.conf"))) + [str(root / "etc/sddm.conf")]:
        u = parse_unit(journal.read(f))
        if u.get("Autologin"):
            login.append(f"SDDM logs in `{first(u, 'Autologin', 'User') or '(default user)'}` to "
                         f"`{first(u, 'Autologin', 'Session') or '(last session)'}` ({Path(f).relative_to(root)})")
    for f in glob.glob(str(root / "etc/gdm*/custom.conf")):
        u = parse_unit(journal.read(f))
        if first(u, "daemon", "AutomaticLoginEnable").lower() == "true":
            login.append(f"GDM logs in `{first(u, 'daemon', 'AutomaticLogin')}` ({Path(f).relative_to(root)})")
    getty = sorted(glob.glob(str(root / "etc/systemd/system/getty@tty1.service.d/*.conf")))
    for f in getty:
        if m := re.search(r"--autologin (\S+)", journal.read(f)):
            login.append(f"tty1 logs in `{m.group(1)}` ({Path(f).relative_to(root)})")
    linger = sorted(p.name for p in (root / "var/lib/systemd/linger").glob("*")) \
        if (root / "var/lib/systemd/linger").is_dir() else []
    L += ["Login:", ""]
    L += [f"- {x}" for x in login] or ["- No automatic login."]
    L.append(f"- Linger (user manager starts at boot, not at login): {', '.join(f'`{u}`' for u in linger) or 'nobody'}")
    L.append("")
    keep = sorted(glob.glob(str(root / "etc/atomic-update.conf.d/*.conf")))
    if keep:
        L += ["Kept across SteamOS updates (/etc/atomic-update.conf.d):", ""]
        for f in keep:
            paths = [ln.strip() for ln in journal.read(f).splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
            if paths:
                L.append(f"- `{Path(f).name}`: " + ", ".join(f"`{p}`" for p in paths))
        L.append("")
    return L


def schedule(u: dict) -> str:
    parts = []
    for key, label in (("OnBootSec", "after boot"), ("OnStartupSec", "after the manager starts"),
                       ("OnActiveSec", "after start"), ("OnUnitActiveSec", "then every"), ("OnCalendar", "")):
        for v in u.get("Timer", {}).get(key, []):
            parts.append(f"{v} {label}".strip() if label else v)
    return ", ".join(parts) or "?"


def user_section(home: Path) -> list[str]:
    d = home / ".config/systemd/user"
    L = [f"## User manager ({home.name})", ""]
    links = wanted_by(d) if d.is_dir() else {}
    files = [f for f in sorted(d.glob("*")) if f.is_file() and not f.is_symlink()] if d.is_dir() else []
    units = {f.name: parse_unit(journal.read(f)) for f in files}
    started_by_timer: dict[str, str] = {}
    trows = []
    for name, u in units.items():
        if name.endswith(".timer"):
            target = first(u, "Timer", "Unit") or name.removesuffix(".timer") + ".service"
            started_by_timer[target] = schedule(u)
            trows.append([f"`{name}`", f"`{target}`", schedule(u), ", ".join(links.get(name, [])) or "not enabled"])
    rows = []
    for name, u in units.items():
        if not name.endswith((".service", ".socket", ".path")):
            continue
        by = links.get(name, []) + ([f"timer ({started_by_timer[name]})"] if name in started_by_timer else [])
        exe = first(u, "Service", "ExecStart").split()
        rows.append([f"`{name}`", _cell(first(u, "Unit", "Description")), ", ".join(by) or "on demand",
                     f"`{os.path.basename(exe[0].lstrip('-@+!'))}`" if exe else ""])
    L += ["Units in `~/.config/systemd/user`:", ""] + (table(["Unit", "What", "Started by", "Runs"], rows) or ["None.", ""])
    if trows:
        L += ["Timers:", ""] + table(["Timer", "Starts", "When", "Enabled by"], trows)
    q = home / ".config/containers/systemd"
    qrows = []
    for f in sorted(q.glob("*.container")) if q.is_dir() else []:
        u = parse_unit(journal.read(f))
        img = first(u, "Container", "Image")
        qrows.append([f"`{f.stem}`", _cell(img.split("@")[0], 50), ", ".join(u.get("Container", {}).get("PublishPort", []))
                      or "–", first(u, "Install", "WantedBy") or "on demand / by a timer"])
    if qrows:
        L += ["Quadlets (`~/.config/containers/systemd`, each a `<name>.service`):", ""]
        L += table(["Container", "Image", "Ports", "Started by"], qrows)
    auto = home / ".config/autostart"
    arows = []
    for f in sorted(auto.glob("*.desktop")) if auto.is_dir() else []:
        u = parse_unit(journal.read(f))
        hidden = first(u, "Desktop Entry", "Hidden").lower() == "true"
        arows.append([_cell(first(u, "Desktop Entry", "Name") or f.stem, 40),
                      f"`{_cell(first(u, 'Desktop Entry', 'Exec'), 70)}`", "off" if hidden else "on"])
    if arows:
        L += ["Desktop autostart (`~/.config/autostart`):", ""] + table(["App", "Runs", "State"], arows)
    return L


def containers_section() -> list[str]:
    tool = "podman" if journal.run(["podman", "--version"]) else "docker" if journal.run(["docker", "--version"]) else ""
    if not tool:
        return []
    names = [n for n in journal.run([tool, "ps", "-a", "--format", "{{.Names}}"], timeout=30).split() if n]
    if not names:
        return []
    fmt = ("{{.Name}}|{{.HostConfig.RestartPolicy.Name}}|{{index .Config.Labels \"com.docker.compose.project\"}}|"
           + ("{{.State.StoppedByUser}}" if tool == "podman" else "") + "|{{.State.Status}}|"
           + ("{{index .Config.Labels \"PODMAN_SYSTEMD_UNIT\"}}" if tool == "podman" else ""))
    groups: dict[str, dict[str, list[str]]] = {}
    for text in journal.run([tool, "inspect", "--format", fmt, *names], timeout=60).splitlines():
        name, policy, project, by_user, status, unit = (text.split("|") + [""] * 6)[:6]
        name = name.lstrip("/")
        if unit:
            fate = "started by a systemd unit (Quadlet)"
            project = unit
        elif policy in ("always", "unless-stopped") and by_user != "true":
            fate = "comes back at boot"
        elif policy in ("always", "unless-stopped"):
            fate = "stopped by hand, stays down"
        elif policy == "on-failure":
            fate = "restarted only after a failure"
        else:
            fate = "no restart policy (started by hand, or by a unit of its own)"
        groups.setdefault(fate, {}).setdefault(project or "(no compose project)", []).append(f"{name} ({status})")
    L = [f"## Containers ({tool})", "",
         "Started at boot by the container engine's restart service when their restart policy is `always` or "
         "`unless-stopped`; one stopped by hand stays down.", ""]
    for fate in ("comes back at boot", "started by a systemd unit (Quadlet)", "stopped by hand, stays down",
                 "restarted only after a failure", "no restart policy (started by hand, or by a unit of its own)"):
        if fate in groups:
            L += [f"{fate[0].upper()}{fate[1:]}:", ""]
            L += [f"- {proj}: {', '.join(sorted(ns))}" for proj, ns in sorted(groups[fate].items())] + [""]
    return L


def screen_section(cfg: dict) -> list[str]:
    s = cfg["screen"]
    L = ["## The boot screen", ""]
    if not s["enabled"]:
        return L + ["Off (`[screen] enabled = false`).", ""]
    L.append("After boot in a graphical session, `bashos-boot-screen.service` opens, once per boot:")
    L.append("")
    for w in s["windows"]:
        what = ", ".join(t["name"] for t in w.get("tabs", [])) if w.get("kind") == "browser" \
            else " ".join(w.get("command", []))
        L.append(f"- **{w.get('title') or w['name']}** ({w.get('kind', 'app')}, {w.get('slot', 'right')}): {_cell(what, 160)}")
    L += ["- **the boot report** (`bashos boot summary`), centred, on top", ""]
    return L


def document(cfg: dict, root: Path = Path("/"), home: Path | None = None) -> str:
    home = home or config.home()
    osr = journal.os_release()
    L = [f"# Startup: {os.uname().nodename}", "",
         f"> What starts at boot on this machine, read off it by `bashos boot doc` on "
         f"{datetime.now():%Y-%m-%d %H:%M}: {osr.get('PRETTY_NAME', '?')}, kernel {os.uname().release}. Local "
         "additions only; the units the OS ships are not listed.", ""]
    L += system_section(root)
    L += user_section(home)
    L += containers_section()
    L += screen_section(cfg)
    caps = sorted((config.data_dir() / "boots").glob("*-*"))
    if caps and (summ := journal.load_json(caps[-1] / "summary.json")):
        t, c = summ.get("timing", {}), summ.get("counts", {})
        found = ", ".join(f"{c[k]} {k}" for k in ("critical", "high", "warn") if c.get(k)) or "nothing to report"
        L += ["## The last captured boot", "",
              f"{datetime.fromtimestamp(summ['boot_time']):%Y-%m-%d %H:%M}: firmware {journal.fmt_s(t.get('firmware'))}, "
              f"kernel {journal.fmt_s(t.get('kernel'))}, services {journal.fmt_s(t.get('userspace'))}, desktop "
              f"ready {journal.fmt_s(t.get('desktop_ready'))} after kernel start; "
              f"findings: {found}. `bashos boot show` for the report.", ""]
    return "\n".join(L).rstrip() + "\n"
