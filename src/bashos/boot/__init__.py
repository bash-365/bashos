"""bashos boot — what happened at boot, and the machine's own screen after it (docs/BOOT.md).

Standard library only, and outside the kernel: `bin/bashos boot …` runs it before any virtualenv
exists, so it still works when the rest of bashOS does not, and the timer that runs it has a bare
PATH (ADR 0006).

    capture   a few minutes into each boot (bashos-boot-review.timer): the journal from power-on,
              saved before rotation can drop it, checked, and written up as report.md,
              summary.json and startup.md; one alert per boot
    summary   one screen: the capture's findings, the boot's timing, a health check made now
    screen    after boot, in a graphical session (bashos-boot-screen.service): the windows the
              settings name (monitors in a browser, terminals, apps), then the summary on top
    doc       what starts at boot on this machine, as Markdown
    install   the units, for a machine without the OS layer (SteamOS)

Machine-specific knowledge (devices that must exist, known noise, fix hints, the windows) lives
in ~/.config/bashos/boot.toml, never in this code.
"""

from __future__ import annotations

SEV = ["info", "warn", "high", "critical"]


def rank(severity: str | None) -> int:
    """Position in SEV; -1 for anything else (no finding)."""
    return SEV.index(severity) if severity in SEV else -1
