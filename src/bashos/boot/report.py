"""report.md: a capture written up for a person. Pure: everything it shows is passed in."""

from __future__ import annotations

from datetime import datetime

from .journal import ago, fmt_s


def hints_for(findings: list[dict], hints: dict[str, str]) -> list[str]:
    """What to do, once per hint, in finding order (worst first): a finding's own hint (an [expect] item's), else
    the hint for its rule."""
    out: list[str] = []
    for x in findings:
        h = x.get("hint") or hints.get(x["rule"], "")
        if h and h not in out:
            out.append(h)
    return out


def _cell(text: str) -> str:
    return text.replace("|", "/").replace("`", "")


def report(s: dict, gaps: list, errs: dict, hist: list[dict], blame: tuple[str, str], hints: dict[str, str]) -> str:
    t, u = s["timing"], s["usual"]
    when = datetime.fromtimestamp(s["boot_time"])
    os_name = s.get("pretty") or f"{s.get('os_id', '')} {s['os']}"
    build = f" ({s['build']})" if s.get("build") else ""
    L = [f"# Boot review: {s.get('hostname', '')} {when:%Y-%m-%d %H:%M} (boot {s['boot_id'][:8]})", "",
         f"> {os_name}{build} · kernel {s['kernel']} · BIOS {s['bios'] or '?'} · captured "
         f"{ago(s['captured_at'] - s['boot_time'])} after kernel start · {s['entries']} journal lines saved", ""]
    p = s.get("previous") or {}
    if p:
        end = datetime.fromtimestamp(p["end"])
        L.append(f"Previous boot {p['boot_id'][:8]}: ended {end:%m-%d %H:%M}, "
                 + {True: "clean shutdown", False: "**no clean shutdown**", None: "end unknown"}[p.get("clean")]
                 + (f", ran {ago(p['end'] - p['start'])}" if p.get("start") else "") + ".")
        L.append("")
    L += ["## Findings", ""]
    if s["findings"]:
        L += ["| | Finding | Detail |", "|---|---|---|"]
        for x in s["findings"]:
            L.append(f"| {x['severity'].upper()} | {_cell(x['title'])} | {_cell(x['detail'])} |")
    else:
        L.append("Nothing to report.")
    todo = hints_for(s["findings"], hints)
    if todo:
        L += ["", "## What to do", ""] + [f"- {h}" for h in todo]
    L += ["", "## Timing", "", "| Phase | This boot | Usual (median of last 10) |", "|---|---|---|"]
    for k, label in (("firmware", "Firmware / POST"), ("loader", "Boot loader"), ("kernel", "Kernel + initramfs"),
                     ("userspace", "System services"), ("total", "Total to boot finished"),
                     ("desktop_ready", "Desktop session ready (since kernel start)")):
        L.append(f"| {label} | {fmt_s(t.get(k))} | {fmt_s(u.get(k)) if u.get(k) else '–'} |")
    if gaps:
        L += ["", "## Gaps in the early kernel log", "", "| Gap | At | Next line |", "|---|---|---|"]
        for g, a, b in sorted(gaps, key=lambda x: x[1]["t"])[:12]:
            L.append(f"| {g:.1f} s | {a['t']:.1f} s | {_cell(b['msg'][:110])} |")
    system, user = blame
    if system or user:
        L += ["", "## Slowest units", "", "```", *system.splitlines()[:8], "--- user ---", *user.splitlines()[:8], "```"]
    if errs:
        seen: set[str] = set()
        for h in hist[-5:]:
            seen.update(h.get("error_patterns", []))
        L += ["", "## Error lines by pattern", "", "| Count | New | Pattern |", "|---|---|---|"]
        for fp, n in sorted(errs.items(), key=lambda x: -x[1])[:25]:
            L.append(f"| {n} | {'new' if hist and fp not in seen else ''} | `{_cell(fp[:140])}` |")
    if s.get("loops"):
        L += ["", "## Repeating failures (still going at the capture)", "", "| Count | Every | Since | Source | Line |",
              "|---|---|---|---|---|"]
        for lp in s["loops"][:15]:
            L.append(f"| {lp['count']} | {lp['every_s']:.0f} s | {fmt_s(lp['first_s'])} | {_cell(lp['source'])} | "
                     f"`{_cell(lp['pattern'][:120])}` |")
    if s.get("floods"):
        L += ["", "## Steady log volume after the boot burst (median lines a minute)", ""]
        L += [f"- {k}: {v}" for k, v in sorted(s["floods"].items(), key=lambda x: -x[1])]
    etc = s.get("etc") or {}
    if etc.get("dropped") or etc.get("unprotected"):
        L += ["", "## /etc and SteamOS updates", ""]
        if etc.get("dropped"):
            L += ["Dropped by the last update, still missing (copies in /etc/previous):", ""]
            L += [f"- `{p}`" for p in etc["dropped"]] + [""]
        if etc.get("unprotected"):
            L += ["Would be dropped by the next update (on no keep-list):", ""]
            L += [f"- `{p}`" for p in etc["unprotected"]]
    L += ["", "## Files", "",
          "- `journal.txt.xz`: the whole journal to the capture (`xzless`), sorted by true time since kernel start",
          "- `kernel.txt.xz`: kernel lines only · `previous-end.txt`: wtmp and the previous boot's last lines",
          "- `units.txt`: systemd-analyze, blame, critical chains · `boot.svg`: boot chart",
          "- `startup.md`: what starts at boot (`bashos boot doc`) · `summary.json`: all of the above as data", ""]
    return "\n".join(L)
