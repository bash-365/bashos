"""Settings: ~/.config/bashos/boot.toml over DEFAULTS. docs/BOOT.md describes every key.

Tables merge key by key. A list replaces the default list, except the [ignore] lists, which add
to the built-in ones (so a machine's own noise never drops what bashOS already knows is noise).
"""

from __future__ import annotations

import copy
import os
import tomllib
from pathlib import Path


def home() -> Path:
    return Path(os.environ.get("HOME") or Path.home())


def config_path() -> Path:
    return Path(os.environ.get("BASHOS_BOOT_CONFIG") or home() / ".config/bashos/boot.toml")


def data_dir() -> Path:
    """Captures (boots/<date>-<boot id>/), history.jsonl and the `latest` link."""
    return Path(os.environ.get("BASHOS_BOOT_DATA") or home() / ".local/share/bashos/boot")


def state_dir() -> Path:
    """What was already reported, and which boot the screen last ran for."""
    return Path(os.environ.get("BASHOS_BOOT_STATE") or home() / ".local/state/bashos/boot")


def source_root() -> Path | None:
    """The bashOS source tree this package runs from (bin/, os/), or None when installed as a wheel."""
    root = Path(__file__).resolve().parents[3]
    return root if (root / "os" / "os.sh").is_file() else None


def expand(path: str) -> Path:
    return Path(path.replace("~", str(home()), 1) if path.startswith("~") else path)


# What to do about a finding, by rule. A machine adds its own (or blanks one) under [hints].
HINTS: dict[str, str] = {
    "missing-device": "A device that should exist after boot is missing: check its driver and firmware "
                      "(journalctl -k -b | grep -i <driver>)",
    "firmware-missing": "Firmware not found: install the file the kernel names, or restore it if an OS "
                        "update dropped it",
    "firmware-guard": "A module was held back because its firmware is missing (BASHOS_FIRMWARE_GUARDS): "
                      "restore the file, then sudo modprobe <module>",
    "usb-enumeration": "A USB device stopped answering: replug it; a built-in one only recovers when it "
                       "loses standby power (shut down, power supply off for 60 s)",
    "usb-reset-loop": "A driver keeps resetting a USB device, usually for missing firmware: see the "
                      "kernel log in bashos boot dir",
    "gpu-fault": "GPU faults at boot: journalctl -k -b | grep -i amdgpu",
    "check-failed": "A boot check broke: journalctl --user -u bashos-boot-review -b has the trace; "
                    "report it as a bashos bug",
    "failed-unit": "A unit failed: systemctl [--user] status <unit>; journalctl [--user] -u <unit> -b",
    "restart-loop": "A unit keeps restarting: journalctl [--user] -u <unit> -b",
    "not-mounted": "A drive isn't mounted: findmnt <path>; lsblk -f",
    "ordering-cycle": "systemd dropped a job to break an ordering cycle: the detail in bashos boot show",
    "unclean-shutdown": "The previous boot didn't shut down cleanly: previous-end.txt in bashos boot dir",
    "etc-dropped": "The last SteamOS update dropped /etc files: the copies are in /etc/previous; put them "
                   "back and add them to a keep-list in /etc/atomic-update.conf.d/",
    "journal-archive-stale": "The journal archive is behind: check its unit and run its sync",
}

DEFAULTS: dict = {
    "keep_boots": 0,        # capture folders kept; 0 = all (about 1 MB each)
    "window_min": 15,       # journal saved and analysed: power-on to the capture, at most this long
    "thresholds": {
        "kernel_s": 15,             # kernel + initramfs (3-5 s is normal on a desktop)
        "userspace_s": 20,          # system manager start to boot finished
        "firmware_s": 30,           # POST; long after memory retraining or BIOS changes (info only)
        "desktop_lag_s": 30,        # desktop session ready this long after the system finished
        "regression_factor": 1.4,   # total boot time vs the median of recent boots …
        "regression_min_s": 15,     # … and at least this many seconds more
        "gap_s": 3,                 # gaps in the early kernel log listed in the report
        "flood_per_min": 150,       # one source logging more than this a minute, steadily
        "journal_min_h": 12,        # the system journal should reach back at least this far
        "usb_resets": 20,           # USB resets of one device: a driver retry loop
        "loop_repeats": 5,          # the same failure line from one source at least this often …
        "loop_span_s": 120,         # … over at least this long, and still repeating: a retry loop
        "unit_restarts": 3,         # systemd restarted one unit at least this often
    },
    "expect": {
        "paths": [],    # [{path = "<glob>", label = "..."}]: must exist after boot
        "mounts": [],   # mount points that must be mounted
        "usb": [],      # [{id = "vendor:product", label = "..."}]: USB devices that must be present
    },
    "ignore": {
        "firmware": [],                                 # firmware files whose load failure is harmless
        "units": r"^(drkonqi|app-|run-|localloop-)",    # failed units never reported (a regex)
        "errors": [],                                   # regexes: error lines not worth listing
        "loops": [                                      # regexes on "source: message"
            r"^foreground_booster: Can't open dmem",    # KDE's plasma-foreground-booster, every window switch
        ],
        "etc": [                                        # /etc paths SteamOS rewrites itself (keep-list syntax)
            "/etc/previous/**", "/etc/ld.so.cache", "/etc/.pwd.lock", "/etc/.updated", "/etc/printcap",
            "/etc/cups/**", "/etc/pacman.d/**", "/etc/vconsole.conf", "/etc/steamos-atomupd/remote-info.conf",
            "/etc/udev/hwdb.bin", "/etc/README", "**.bak", "**.bak-*", "**.old", "**.orig", "**.pacnew",
            "**.pacsave", "**.stock-*", "**~",
        ],
    },
    "hints": HINTS,
    "alert": {
        "min": "warn",          # a capture with a finding at this level or worse alerts, once per boot
        "desktop": "high",      # … and pops up on the desktop at this level or worse ("off": never)
        "command": [],          # also run this (argv), the summary as JSON on stdin
    },
    "archive": {"state": ""},   # a journal archiver's state.json: report it stale or short (optional)
    "health": {
        "system_units": [],     # system services that must be active (user services: every enabled one)
        "endpoints": [],        # [{name, url}] that must answer, besides the screen's browser tabs
        "alerts_db": "",        # a SQLite file with an alerts(ts, severity, title) table: alerts since boot
        "temps": {"cpu": 90, "gpu": 100, "nvme": 75},   # °C at or above which a reading is a problem
    },
    "screen": {
        "enabled": True,
        "backend": "auto",      # auto | kde | hyprland | none
        "browser": "auto",      # auto (Firefox, Flatpak first) | an argv list
        "terminal": "auto",     # auto (Konsole on KDE, xdg-terminal-exec on Hyprland, else foot) | argv
        "wait_desktop_s": 120,
        "wait_monitors_s": 300, # open the browser once every tab's check answers, or after this long
        "wait_capture_s": 600,  # the summary waits this long for this boot's capture
        "browser_width": 0.56,  # left slot: this share of the screen width; the right slot gets the rest
        "right_split": 0.6,     # right slot, two or more windows: the first gets this share of the height
        "report_size": [0.62, 0.86],
        # [{name, kind = browser|terminal|app, slot = left|right, tabs = [{name, url, check}],
        #   command = [...], cwd, title, match}]; the summary always opens last, centred
        "windows": [],
    },
}


def merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in over.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load(path: Path | None = None) -> dict:
    cfg = copy.deepcopy(DEFAULTS)
    p = path or config_path()
    if p.exists():
        user = tomllib.loads(p.read_text())
        cfg = merge(cfg, user)
        for key, value in user.get("ignore", {}).items():
            if isinstance(value, list):
                cfg["ignore"][key] = DEFAULTS["ignore"][key] + value
    return cfg
