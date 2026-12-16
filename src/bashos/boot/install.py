"""`bashos boot install`: the boot units on a machine without the OS layer.

`bashos os install` puts the units in /usr/local/lib/systemd/user. SteamOS's /usr is read-only and its updates
replace it, so here they go to ~/.config/systemd/user instead: the OS layer's own unit files
(os/systemd/user/bashos-boot-*), with /usr/local/bin/bashos pointed at this checkout's bin/bashos. The settings file
is created once from os/config/boot.toml and never rewritten.
"""

from __future__ import annotations

from pathlib import Path

from . import config, journal

UNITS = ("bashos-boot-review.service", "bashos-boot-review.timer", "bashos-boot-screen.service")
MARK = "# Installed by `bashos boot install`"


def unit_text(root: Path, unit: str) -> str:
    src = root / "os/systemd/user" / unit
    return (f"{MARK} from {src}; change that file and reinstall.\n"
            + src.read_text().replace("/usr/local/bin/bashos", str(root / "bin/bashos")))


def install(dry_run: bool = False, uninstall: bool = False, screen: bool = True) -> int:
    root = config.source_root()
    if root is None:
        print("bashos boot install needs the bashOS source tree (a git checkout), not the wheel")
        return 1
    dst = config.home() / ".config/systemd/user"
    say = (lambda msg: print(f"  would: {msg}")) if dry_run else (lambda msg: print(f"  {msg}"))

    def systemctl(*args: str) -> None:
        if dry_run:
            say("systemctl --user " + " ".join(args))
        elif journal.call(["systemctl", "--user", *args]) != 0:
            print(f"  systemctl --user {' '.join(args)} failed")

    if uninstall:
        for unit in ("bashos-boot-review.timer", "bashos-boot-screen.service"):
            systemctl("disable", "--now", unit)
        for unit in UNITS:
            f = dst / unit
            if f.is_file() and f.read_text().startswith(MARK):
                say(f"remove {f}")
                if not dry_run:
                    f.unlink()
        systemctl("daemon-reload")
        print(f"kept: {config.config_path()} and the captures in {config.data_dir()}")
        return 0

    for unit in UNITS:
        text, f = unit_text(root, unit), dst / unit
        if f.is_file() and f.read_text() == text:
            print(f"  unchanged {f}")
            continue
        if f.exists() and not f.read_text().startswith(MARK):
            print(f"  kept {f}: not written by bashos boot install (move it aside to install over it)")
            continue
        say(f"write {f}")
        if not dry_run:
            dst.mkdir(parents=True, exist_ok=True)
            f.write_text(text)
    cfg = config.config_path()
    if cfg.exists():
        print(f"  kept {cfg} (the machine's settings)")
    else:
        say(f"create {cfg} from {root / 'os/config/boot.toml'}")
        if not dry_run:
            cfg.parent.mkdir(parents=True, exist_ok=True)
            cfg.write_text((root / "os/config/boot.toml").read_text())
    systemctl("daemon-reload")
    # one unit per call: given a list, systemctl enables none of it when one is missing
    systemctl("enable", "bashos-boot-review.timer")
    systemctl("enable" if screen else "disable", "bashos-boot-screen.service")
    print("installed: a capture 4 minutes into each boot" + (", and the boot screen after it" if screen else "")
          + " — from the next boot (bashos boot capture runs one now)")
    if dry_run:
        print("\ndry run: nothing was changed")
    return 0
