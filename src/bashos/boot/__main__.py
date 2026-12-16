"""`python3 -m bashos.boot` — what `bin/bashos boot …` runs, before any virtualenv (docs/BOOT.md)."""

from __future__ import annotations

import argparse
import sys

USAGE = """bashos boot — what happened at boot, and the machine's screen after it (docs/BOOT.md)

  summary [N|ID] [--wait]   one screen: findings, timing, a health check made now (N boots back, or a boot id)
  show [N|ID]               the full report (report.md)
  list [N]                  one line per captured boot
  dir [N|ID]                a capture's folder
  doc [--write PATH]        what starts at boot on this machine, as Markdown
  capture [--force] [--no-alert]   what bashos-boot-review.timer runs; --force recaptures this boot
  screen [--force] [--no-wait] [--only NAME]   what bashos-boot-screen.service runs; --force opens it again
  install [-n] [--review-only] [--uninstall]   the units, on a machine without the OS layer (SteamOS)

Settings: ~/.config/bashos/boot.toml · captures: ~/.local/share/bashos/boot/boots/"""


def cmd_list(n: int) -> int:
    from datetime import datetime

    from .capture import history

    hist = history()[-n:]
    if not hist:
        print("no captures yet (bashos boot capture)")
        return 0
    print(f"{'boot':<17} {'id':<8} {'OS':<20} {'fw':>6} {'kernel':>7} {'svc':>6} {'desktop':>8} {'total':>7}  "
          f"{'H':>2} {'W':>2}  previous end")
    for h in hist:
        t, c, p = h.get("timing", {}), h.get("counts", {}), h.get("previous") or {}

        def g(k: str, t: dict = t) -> str:
            return f"{t[k]:.1f}" if t.get(k) else "–"
        prev = {True: "clean", False: "UNCLEAN", None: "?"}[p.get("clean")] if p else ""
        os_name = f"{h.get('os', '')} {h.get('build', '')}".strip()
        print(f"{datetime.fromtimestamp(h['boot_time']):%Y-%m-%d %H:%M} {h['boot_id'][:8]} {os_name:<20} "
              f"{g('firmware'):>6} {g('kernel'):>7} {g('userspace'):>6} {g('desktop_ready'):>8} {g('total'):>7}  "
              f"{c.get('high', 0) + c.get('critical', 0):>2} {c.get('warn', 0):>2}  {prev}")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(USAGE)
        return 0
    p = argparse.ArgumentParser(prog="bashos boot", usage=USAGE, add_help=False)
    p.add_argument("cmd")
    p.add_argument("target", nargs="?")
    for flag in ("--wait", "--force", "--no-alert", "--no-wait", "--review-only", "--uninstall", "--color"):
        p.add_argument(flag, action="store_true")
    p.add_argument("-n", "--dry-run", action="store_true")
    p.add_argument("--only")
    p.add_argument("--write")
    a = p.parse_args(argv)

    if a.cmd == "summary":
        from .summary import cmd_summary

        return cmd_summary(a.target, a.wait, color=True if a.color else None)
    if a.cmd in ("show", "dir"):
        from .capture import pick

        d = pick(a.target)
        if not d:
            print("no such capture; bashos boot list shows them", file=sys.stderr)
            return 1
        print(d if a.cmd == "dir" else (d / "report.md").read_text())
        return 0
    if a.cmd == "list":
        return cmd_list(int(a.target) if a.target and a.target.isdigit() else 20)
    if a.cmd == "capture":
        from .capture import capture

        return capture(force=a.force, alert=not a.no_alert)
    if a.cmd == "screen":
        from .screen import cmd_screen

        return cmd_screen(force=a.force, wait=not a.no_wait, only=a.only)
    if a.cmd == "doc":
        from . import config
        from .inventory import document

        text = document(config.load())
        if a.write:
            with open(a.write, "w") as f:
                f.write(text)
            print(f"wrote {a.write}")
        else:
            print(text, end="")
        return 0
    if a.cmd == "install":
        from .install import install

        return install(dry_run=a.dry_run, uninstall=a.uninstall, screen=not a.review_only)
    print(f"bashos boot: unknown command {a.cmd!r}\n\n{USAGE}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
