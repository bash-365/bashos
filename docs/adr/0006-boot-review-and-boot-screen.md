# ADR 0006 — Boot review and the boot screen are a standard-library bashOS package that runs before the virtualenv

> `bashos boot` (capture and check each boot, show the result and the machine's monitors on its screen, list what starts at boot) lives in `src/bashos/boot/` as standard-library Python, runs from `bin/bashos` before the virtualenv like `chui` and `os`, and installs through the OS layer or, on a machine without it, from a checkout.

- **Status**: proposed
- **Date**: 2026-12-13
- **Deciders**: the maintainer (asked for the capability to be "abstracted as part of bashos"), with Claude Code
- **Related**: [docs/BOOT.md](../BOOT.md), [ADR 0005](0005-bashos-is-amrchy-plus-a-layer.md), [docs/FORGE.md](../FORGE.md), the X870E desktop's machine profile (`one-os/machines/x870e-dark-hero.yaml`)

## Context

bashOS's machine, the X870E desktop, runs SteamOS today. A SteamOS update dropped the MT7927's firmware, its Bluetooth retried the missing file about 49,000 times and wedged until a power drain, the kernel phase of every boot grew from 4 to 68 seconds, and SteamOS's 50 MB journal rotated most of it away before anyone looked. Two scripts written on the box (a boot review and a boot screen) found and showed all of it: they captured each boot before rotation, checked it, alerted once, and after each boot opened the machine's monitors and a one-screen report on its display. They lived outside any repository, hard-wired that machine's devices, tools and window layout, and imported a local health daemon to deliver alerts.

The capability is general: any bashOS machine benefits from a record of every boot and a report on its screen, and the same failures (missing firmware, a silent USB device, a retry loop, an ordering cycle, a journal too short to hold a boot) recur across machines. What differs per machine is data: which devices must exist, what noise is normal, what to do about a finding, which windows to open.

Three forces shape where it goes. A boot diagnostic must work when the rest of bashOS doesn't: a broken or missing virtualenv is exactly the kind of thing it should report, not die of. The OS layer's rule is plain bash with no Python dependency, but the checks (JSON journals, medians, TOML settings, a Markdown report) are far clearer in Python. And the machine it came from runs SteamOS, where the OS layer can't install (read-only `/usr`, no pacman).

## Decision

- **A standard-library package.** `src/bashos/boot/` imports nothing outside Python's standard library (dbus-python is an optional extra on KDE, imported where needed). A test enforces it.
- **It runs before the virtualenv.** `bin/bashos` dispatches `boot` the way it dispatches `chui`, `os` and `one-os`: `python3 -m bashos.boot` with the source tree on `PYTHONPATH`. The Typer `bashos boot` command forwards to the same `main()`. Units call `/usr/local/bin/bashos boot …`, which reaches that path.
- **Synchronous, outside the kernel.** Like `bin/os-health`, it is a batch tool that runs commands and reads files; it never touches the kernel, a loop, the engine or the tool policy, so the "everything is async" rule (a kernel rule) does not bind it. Every external command goes through one function (`journal.run`) that tests replace.
- **Machine knowledge is data.** `~/.config/bashos/boot.toml` holds expected devices and mounts, known noise, fix hints, alert delivery (a command, not an import), extra health checks, and the screen's windows; `DEFAULTS` in `config.py` holds only what is true of every machine.
- **Two install paths, one set of units.** The OS layer ships `bashos-boot-review.{timer,service}` and `bashos-boot-screen.service` in `os/systemd/user/`, installs them in its system phase, and enables them in a new user phase `boot` (`BASHOS_BOOT=on|review|off`). On a machine without the layer, `bashos boot install` writes the same files into `~/.config/systemd/user`, pointed at the checkout. The screen unit is wanted by `graphical-session.target` with no `After=` on it (the pair would be an ordering cycle); it decides at run time whether the session can show windows.
- **Layout is computed once, applied per desktop.** The screen computes each window's place as fractions of the screen; a KWin script (KDE) or `hyprctl` (Hyprland) applies it, and any other session gets the windows unplaced.
- **Prevention in the OS layer.** `BASHOS_FIRMWARE_GUARDS` writes a modprobe `install` rule per module that loads it only when its firmware is loadable, and logs the refusal for the next capture.

## Consequences

**Positive**

- Every bashOS machine gets a record of each boot that survives journal rotation, one alert per bad boot, and a report on its screen; a machine's specifics are a settings file, diffable and portable.
- It keeps working when the virtualenv is broken, the network is down, or only the system Python exists.
- SteamOS machines get it today, from a checkout, with the same units a bashOS install uses.
- The startup inventory (`bashos boot doc`) is generated, and every capture keeps a copy, so a startup change shows up as a diff between boots.

**Negative**

- A second Python entry point besides the Typer CLI, with its own argument parsing (argparse), kept in step by the passthrough test.
- It needs Python 3.11 or newer on the machine (`tomllib`), which Debian 13, Arch and SteamOS 3.9 ship.
- The window placement depends on desktop internals (KWin's scripting API, `hyprctl`); a desktop update can break placement, though not the windows or the capture.
- The Hyprland backend is tested offline only (its batch is generated and checked; no Hyprland session in CI).

## Alternatives considered

- **Keep it as scripts on the machine** — what existed; no review, no tests, no other machine benefits, and nothing survives a reinstall.
- **Plain bash in `os/`** — the layer's own style, but parsing journal JSON, medians and TOML in bash means `jq` and much more code; and it would still need the layer, which SteamOS can't take.
- **A module in the Typer CLI on the full virtualenv** — the natural home for a command, but the timer would then depend on the very environment it should be able to report broken.
- **A Textual desktop app** — the desktop is a view of the kernel and only runs where bashOS's desktop runs; a "Boot" app reading the same captures can come later.

## Supersedes / Superseded by

- Supersedes: none
- Superseded by: none
