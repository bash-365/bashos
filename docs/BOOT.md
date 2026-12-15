# Boot review and the boot screen

> `bashos boot` captures and checks every boot a few minutes in, then puts a one-screen boot report and the machine's monitors on its display; what is normal for a machine lives in its settings, never in the code.

A machine that boots unattended fails quietly: a device that never came up, a firmware file an update dropped, a driver retrying in a loop until the journal rotates the evidence away. `bashos boot` saves each boot's start before that can happen, checks it, and shows the result where someone will see it: on the machine's own screen right after boot, in `bashos boot summary` from any terminal, and as one alert per boot. The decision behind its shape is [ADR 0006](adr/0006-boot-review-and-boot-screen.md).

## Use

```bash
bashos boot summary              # this boot: findings, timing, what to do, and a health check made now
bashos boot summary 1            # the previous boot (N boots back, or a boot id prefix)
bashos boot show                 # the full report (report.md)
bashos boot list                 # one line per captured boot: phase times, findings, how it ended
bashos boot doc                  # what starts at boot on this machine, as Markdown (--write FILE)
bashos boot capture --force      # capture this boot again (the timer does it once, 4 min in)
bashos boot screen --force       # open the boot screen again
bashos boot install [-n]         # the units on a machine without the OS layer (SteamOS)
```

`bin/bashos boot …` runs before any virtualenv exists, with the system's `python3` (3.11 or newer): the package is standard-library only, so a broken or missing virtualenv never takes the boot diagnostic down with it.

## What a capture checks

`bashos-boot-review.timer` runs `bashos boot capture` 4 minutes after the user manager starts: late enough for the session and its services to settle, early enough that journal rotation hasn't dropped the boot's start. It saves the journal from power-on (kernel lines at their true time: the journal stamps the early ones tens of seconds late) and checks:

| Rule | Finding | Severity |
| --- | --- | --- |
| `slow-kernel`, `slow-userspace`, `slow-desktop`, `boot-regression` | A phase over its threshold, or the whole boot slower than the median of the last 10; the report lists the biggest gaps in the early kernel log, which is where a slow kernel phase went | high (kernel), warn |
| `firmware-missing` | Firmware the kernel asked for and didn't find (minus `[ignore] firmware`) | high |
| `firmware-guard` | A module held back by a [firmware guard](#firmware-guards) | high |
| `usb-enumeration`, `usb-reset-loop` | A USB device that never answered, or one a driver reset over and over | warn, high |
| `gpu-fault` | amdgpu page faults, ring timeouts, GPU resets | high |
| `missing-device`, `not-mounted` | Something `[expect]` names isn't there: a sysfs path, a USB id, a mount | high |
| `failed-unit`, `unit-skipped`, `restart-loop` | Failed units; local units skipped by a condition; units systemd kept restarting | high, warn |
| `retry-loop` | The same failure line from one source, again and again, still going (the source named: every Flatpak app logs as `flatpak`, so its app id is added) | warn |
| `ordering-cycle` | Jobs systemd dropped to break an ordering cycle | high |
| `journal-flood`, `journal-short`, `journal-rotated` | A source logging steadily over `flood_per_min`; a journal reaching back under `journal_min_h`; the previous boot's start already rotated away | warn |
| `unclean-shutdown` | The previous boot ended with no shutdown record | warn |
| `new-errors` | Error-line patterns not seen in the last 5 boots | warn |
| `etc-dropped`, `etc-unprotected` | SteamOS only: `/etc` files the last update dropped, and changes the next one would drop (on no keep-list) | high, warn |
| `os-updated`, `bios-changed`, `coredumps` | What changed since the last boot; crash dumps since boot | info, warn |
| `check-failed` | A check broke on this boot's data. The other checks still run and the capture is still written; the trace is in `journalctl --user -u bashos-boot-review -b` | warn |

A capture is a folder, `~/.local/share/bashos/boot/boots/<date>-<boot id>/`:

| File | What |
| --- | --- |
| `report.md` | Findings, what to do, timing against recent boots, slowest units, kernel-log gaps, error patterns (new ones marked), repeating failures, how the previous boot ended |
| `summary.json` | The same as data; a line per boot also goes to `../history.jsonl` |
| `journal.txt.xz`, `kernel.txt.xz` | The journal from power-on to the capture, and its kernel part |
| `previous-end.txt` | wtmp and the previous boot's last lines |
| `units.txt`, `boot.svg` | `systemd-analyze` blame and critical chains, system and user; the boot chart |
| `startup.md` | What starts at boot, as it was this boot (`bashos boot doc`): diff two boots' copies to see a startup change |

A capture with a finding at `[alert] min` or worse alerts once per boot: on the desktop at `[alert] desktop` and worse, and through `[alert] command`, which gets the alert as JSON on stdin (and `BASHOS_BOOT_SEVERITY`, `BASHOS_BOOT_TITLE`, `BASHOS_BOOT_REPORT` in its environment) to hand it to whatever the machine already watches.

## The summary

`bashos boot summary` is one screen: **BOOT** (power-on to desktop, each phase, how the previous boot ended), **FINDINGS**, **HEALTH NOW** (checked as it renders: [os-health](../bin/os-health)'s verdicts, enabled user services and `[health] system_units`, containers and their healthchecks, every endpoint the screen's browser tabs and `[health] endpoints` name, the `[expect]` devices, disks and memory, temperatures, alerts since boot from `[health] alerts_db`), **OPENED** (what the boot screen put up) and **NEXT** (the `[hints]` for this boot's findings). With `--wait` it stays open: Enter shows the full report, `r` checks again, `q` closes.

## The boot screen

`bashos-boot-screen.service` starts with the graphical session and runs `bashos boot screen` once per boot:

1. It waits for the desktop, then for every browser tab's `check` URL to answer (at most `wait_monitors_s`), and opens the `[[screen.windows]]`, each as its own transient unit (`app-bashos-boot-<name>.service`), so closing one leaves the rest.
2. It waits for this boot's capture (at most `wait_capture_s`) and opens the summary, `--wait`ed, on top.
3. It places them: `left` windows share the left column (`browser_width` of the screen), `right` windows stack in the rest (the first gets `right_split` of the height), the summary is centred and focused.

| Desktop | How it is placed |
| --- | --- |
| KDE Plasma | A one-shot KWin script, loaded and run over D-Bus (dbus-python, or `qdbus6`); terminals are Konsole |
| Hyprland (Amrchy) | `hyprctl` batches: float, size and move each window on the focused monitor; terminals are `xdg-terminal-exec` |
| Any other graphical session | The windows open where the desktop puts them |
| No display, or Steam's Game Mode | Nothing opens; the capture and its alert still happen |

A browser window is Firefox (Flatpak first) with a profile of its own, so the everyday Firefox and its session are untouched; its window class is `bashos-<name>`, and its `user.js` turns off first-run pages, account prompts and telemetry. Opening the screen again (`--force`) closes that browser first, because a running instance locks its profile.

## What starts at boot

`bashos boot doc` reads off the machine what a person would otherwise write down by hand: the units added under `/etc/systemd/system` (what each runs, which target starts it) and the drop-ins changing stock ones, mounts, module settings, automatic login and linger, the user units and timers under `~/.config/systemd/user`, Quadlets, which containers come back at boot (restart policy `always` or `unless-stopped`, and not stopped by hand) and which stay down, desktop autostart, the boot screen's windows, SteamOS keep-lists, and the last captured boot's timing. Only local additions: the units the OS ships are not listed.

## Installing it

On a bashOS machine, `bashos os install` installs it: the system phase puts the units in `/usr/local/lib/systemd/user`, and the user phase `boot` enables them and creates `~/.config/bashos/boot.toml` once, from [`os/config/boot.toml`](../os/config/boot.toml). `BASHOS_BOOT` in `/etc/bashos/os.conf` is `on` (the capture and the screen, the default), `review` (the capture and its alert only) or `off`; `bashos os status` reports the last capture.

A machine without the OS layer (SteamOS, whose `/usr` is read-only and replaced by every update) gets the same units in `~/.config/systemd/user` from a checkout: `bin/bashos boot install` (`-n` shows the plan, `--review-only` leaves the screen off, `--uninstall` removes them and keeps the settings and captures). The unit files are the OS layer's own, with `/usr/local/bin/bashos` pointed at the checkout's `bin/bashos`.

## Firmware guards

A driver that retries a firmware file that isn't there can wedge its device until standby power is cut: on the X870E desktop, the MT7927's Bluetooth retried a missing file about 49,000 times over 8 hours after a SteamOS update dropped `/etc/firmware`, and only a power drain brought it back. `BASHOS_FIRMWARE_GUARDS` in `/etc/bashos/os.conf` lists `module=firmware/path` pairs; the system phase writes `/etc/modprobe.d/bashos-firmware-guard.conf`, whose `install` rule loads each module only when its file can be loaded (the kernel's extra search path, `/lib/firmware/updates`, `/lib/firmware`; `.zst` and `.xz` too) and otherwise writes the refusal to the kernel log, where the next capture reports it as `firmware-guard`. With the file back, `sudo modprobe <module>` loads it; no power drain.

```bash
BASHOS_FIRMWARE_GUARDS="btusb=mediatek/mt7927/BT_RAM_CODE_MT6639_2_1_hdr.bin"
```

## Settings

`~/.config/bashos/boot.toml`, read at every run. Tables merge with the defaults (`DEFAULTS` in [`src/bashos/boot/config.py`](../src/bashos/boot/config.py)); a list replaces the default list, except the `[ignore]` lists, which add to the built-in ones.

| Key | Default | What |
| --- | --- | --- |
| `keep_boots` | `0` | Capture folders kept (0: all, about 1 MB each) |
| `window_min` | `15` | The journal saved and checked: power-on to the capture, at most this long |
| `[thresholds]` | see `config.py` | `kernel_s` 15, `userspace_s` 20, `firmware_s` 30, `desktop_lag_s` 30, `flood_per_min` 150, `journal_min_h` 12, `usb_resets` 20, `loop_repeats` 5, `loop_span_s` 120, `unit_restarts` 3, … |
| `[expect] paths`, `usb`, `mounts` | `[]` | What must exist after boot: `{ path = "<glob>", label, hint }`, `{ id = "vendor:product", label, hint }`, mount points; a `hint` is what to do when that device is missing, ahead of the rule's |
| `[ignore] firmware`, `errors`, `loops`, `units`, `etc` | built-in noise | Known, harmless: firmware files, error-line regexes, `"source: message"` regexes, a failed-unit regex, `/etc` keep-list globs |
| `[hints] <rule>` | built-in | What to do about a finding of that rule; `""` hides one |
| `[alert] min`, `desktop`, `command` | `warn`, `high`, `[]` | When a boot alerts, when it pops up (`off`: never), and a command that also gets it |
| `[archive] state` | `""` | A journal archiver's state file: report it stale or short, and skip `journal-short` |
| `[health] system_units`, `endpoints`, `alerts_db`, `temps` | `[]`, `[]`, `""`, cpu 90 / gpu 100 / nvme 75 | Extra health checks for the summary |
| `[screen] enabled`, `backend`, `browser`, `terminal` | `true`, `auto`, `auto`, `auto` | The screen; `backend` forces `kde`, `hyprland`, `plain` or `none`; `browser` and `terminal` take an argv (`{title}` and `{class}` are filled in for a terminal) |
| `[screen] wait_desktop_s`, `wait_monitors_s`, `wait_capture_s` | 120, 300, 600 | How long it waits for the desktop, the monitors and the capture |
| `[screen] browser_width`, `right_split`, `report_size` | 0.56, 0.6, [0.62, 0.86] | The layout |
| `[[screen.windows]]` | none | `name`, `kind` (`browser`, `terminal`, `app`), `slot` (`left`, `right`), and `tabs = [{ name, url, check }]` (browser), `command` and `cwd` (terminal, app), `title` (terminal), `match` (app: a substring of its window class or title, for placing it), `quiet` (its output goes nowhere instead of the journal) |

### Example: the X870E desktop on SteamOS

The machine this came from (`one-os/machines/x870e-dark-hero.yaml`), running SteamOS with KDE Plasma, rootless Podman, the hub's fleet stack and twindash:

```toml
[expect]
paths = [
  { path = "/sys/class/bluetooth/hci*", label = "Bluetooth controller (MT7927)", hint = "Bluetooth missing: sudo bash ~/pc-builds/known-issues/mt7927-bluetooth/fix/fix-bluetooth.sh; if it says still wedged: shut down, power supply off 60 s, start" },
  { path = "/sys/class/ieee80211/phy*", label = "Wi-Fi (MT7927)" },
]
mounts = ["/var/mnt/fast", "/var/mnt/llm"]

[ignore]
firmware = ["rtl_nic/rtl8127a-1.fw"]   # eno2 (RTL8127, unused) asks at every boot; r8169 runs without it
loops = ['^fleet-kibana-1: .*Error while trying to load prerelease flag']
etc = ["/etc/systemd/journald.conf.d/size.conf"]   # replaced by zz-retention.conf; size.conf never took effect

[hints]
usb-enumeration = ""   # on this machine, the wedged Bluetooth chip; its own hint covers it
slow-kernel = ""       # 68 s = the kernel waiting on that chip

[alert]
desktop = "off"   # xe-health pops it up already
command = ["python3", "~/.local/share/xe-health/boot_alert.py"]   # into twindash triage: the Mac's poller, the desktop

[archive]
state = "~/.local/state/journal-archive/state.json"

[health]
system_units = ["sshd", "firewalld", "NetworkManager", "bluetooth", "mt7927-firmware-path"]
alerts_db = "~/.local/share/twindash/triage/triage.db"

[[screen.windows]]
name = "monitors"
kind = "browser"
slot = "left"
tabs = [
  { name = "Grafana · x870e overview", url = "http://127.0.0.1:3003/d/xe-overview?refresh=30s", check = "http://127.0.0.1:3003/api/health" },
  { name = "Harness Console", url = "http://127.0.0.1:4001/" },
  { name = "Grafana · fleet log volume", url = "http://127.0.0.1:3001/d/fleet-logs", check = "http://127.0.0.1:3001/api/health" },
  { name = "Kibana · Hosts", url = "http://127.0.0.1:5601/app/dashboards#/view/fleet-hosts", check = "http://127.0.0.1:5601/api/status" },
  { name = "Prometheus · targets", url = "http://127.0.0.1:9091/targets", check = "http://127.0.0.1:9091/-/ready" },
  { name = "Phoenix · LLM traces", url = "http://127.0.0.1:6006/" },
  { name = "Agents Observe", url = "http://127.0.0.1:4981/" },
]

[[screen.windows]]
name = "tui"
kind = "terminal"
title = "xe terminal UI"
command = ["python3", "-m", "twindash", "session"]
cwd = "~/.local/share/twindash"

[[screen.windows]]
name = "podman"
kind = "app"
command = ["flatpak", "run", "io.podman_desktop.PodmanDesktop"]
match = "podman"
quiet = true   # it logs ~250 lines a minute
```

## Files

| Path | What |
| --- | --- |
| [`src/bashos/boot/`](../src/bashos/boot/) | The package: `capture`, `checks`, `journal`, `report`, `health`, `summary`, `screen`, `inventory`, `install`, `config` |
| [`os/systemd/user/bashos-boot-*`](../os/systemd/user/) | `bashos-boot-review.{timer,service}`, `bashos-boot-screen.service` |
| [`os/install/boot.sh`](../os/install/boot.sh), [`os/config/boot.toml`](../os/config/boot.toml) | The install phase; the settings file it creates once |
| `~/.config/bashos/boot.toml` | The machine's settings |
| `~/.local/share/bashos/boot/` | `boots/`, `history.jsonl`, `latest` |
| `~/.local/state/bashos/boot/` | `state.json` (what was already reported), `screen.json` (which boot the screen ran for, what it opened) |
| [`tests/boot/`](../tests/boot/) | Offline tests: the checks on synthetic journals, a capture against a faked system, the screen's plans, layout and backend scripts, the inventory and the install |
