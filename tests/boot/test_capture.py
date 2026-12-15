"""bashos boot end to end, against a faked system: capture, report, summary, the startup inventory, and the
user-level install. Every external command goes through bashos.boot.journal, which the tests replace."""

from __future__ import annotations

import json
import os

import pytest

from bashos.boot import capture, checks, config, install, inventory, journal, summary
from bashos.boot.__main__ import main

BOOT_TIME = 1_797_200_000
BOOT_ID = "879e380240114c3c8dd6d2025484132e"


@pytest.fixture
def machine(tmp_path, monkeypatch):
    """A fake system: the boot, its journal and timing, and no other command answering."""
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("BASHOS_BOOT_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("BASHOS_BOOT_STATE", str(tmp_path / "state"))
    monkeypatch.setenv("BASHOS_BOOT_CONFIG", str(tmp_path / "boot.toml"))
    (tmp_path / "boot.toml").write_text('[hints]\nmissing-device = "power-drain it"\n'
                                        '[expect]\npaths = [{ path = "/nonexistent/hci*", label = "Bluetooth" }]\n')
    info = {"boot_id": BOOT_ID, "boot_time": BOOT_TIME, "hostname": "steamdeck", "os": "3.9.8", "os_id": "steamos",
            "build": "20261208.2", "pretty": "SteamOS", "kernel": "7.2.15-valve1", "bios": "0804",
            "captured_at": BOOT_TIME + 300, "uptime": 300.0}
    kernel = [{"t": 3.4 + i, "rt": BOOT_TIME + 3.4 + i, "prio": 3, "ident": "kernel", "kernel": True, "container": False,
               "msg": "usb 1-6: device descriptor read/64, error -110", "unit": "", "user_unit": "", "src_unit": ""}
              for i in range(4)]
    monkeypatch.setattr(journal, "boot_info", lambda: dict(info))
    monkeypatch.setattr(journal, "journal", lambda boot, until: list(kernel))
    monkeypatch.setattr(journal, "timing", lambda: {"firmware": 28.9, "loader": 0.6, "kernel": 68.5, "initrd": None,
                                                    "userspace": 3.1, "system_ready": 71.6, "total": 101.1,
                                                    "desktop_ready": 75.0})
    monkeypatch.setattr(journal, "run", lambda args, timeout=60, stdin=None: "")
    monkeypatch.setattr(journal, "list_boots", lambda: [])
    monkeypatch.setattr(journal, "wtmp_previous", lambda: (True, None, "reboot ..."))
    monkeypatch.setattr(journal, "journal_oldest", lambda: None)
    monkeypatch.setattr(inventory, "document", lambda cfg, root=None, home=None: "# Startup: steamdeck\n")
    # the fake boot is SteamOS: keep check_etc off this machine's own /etc overlay (on a Steam Deck it has one)
    monkeypatch.setattr(checks, "ETC_UPPER", tmp_path / "etc-upper")
    monkeypatch.setattr(checks, "ETC_PREVIOUS", tmp_path / "etc-previous")
    return tmp_path


def test_a_capture_writes_up_the_boot_once(machine, capsys):
    assert capture.capture(alert=False) == 0
    d = capture.this_boot(BOOT_ID)
    assert d and d.name == f"{__import__('datetime').datetime.fromtimestamp(BOOT_TIME):%Y%m%d-%H%M}-879e3802"
    s = json.loads((d / "summary.json").read_text())
    assert [f["rule"] for f in s["findings"]] == ["slow-kernel", "missing-device", "usb-enumeration"]
    assert s["counts"] == {"info": 0, "warn": 1, "high": 2, "critical": 0}
    report = (d / "report.md").read_text()
    assert report.startswith("# Boot review: steamdeck") and "## What to do\n\n- power-drain it" in report
    assert (d / "startup.md").read_text() == "# Startup: steamdeck\n"
    assert (machine / "data/latest").resolve() == d.resolve()
    assert json.loads((machine / "data/history.jsonl").read_text())["boot_id"] == BOOT_ID
    capsys.readouterr()
    assert capture.capture(alert=False) == 0 and "already captured" in capsys.readouterr().out
    assert capture.capture(force=True, alert=False) == 0


def test_a_check_that_breaks_costs_only_its_own_findings(machine, monkeypatch, capsys):
    def check_loops(entries, cfg):
        raise TypeError("unhashable type: 'list'")
    monkeypatch.setattr(checks, "check_loops", check_loops)
    assert capture.capture(alert=False) == 0
    s = json.loads((capture.this_boot(BOOT_ID) / "summary.json").read_text())
    failed = next(f for f in s["findings"] if f["rule"] == "check-failed")
    assert failed["severity"] == "warn" and failed["title"] == "The loops check failed: TypeError"
    assert "unhashable type" in failed["detail"] and "test_capture.py:" in failed["detail"]
    assert "slow-kernel" in [f["rule"] for f in s["findings"]] and s["loops"] == []
    assert "Traceback" in capsys.readouterr().err


def test_a_capture_cut_short_is_neither_shown_nor_treated_as_done(machine, capsys):
    capture.capture(alert=False)
    done = capture.this_boot(BOOT_ID)
    stub = done.parent / "29991231-2359-deadbeef"   # newer, and without summary.json: a capture that died midway
    stub.mkdir()
    assert capture.pick(None) == done and capture.pick("dead") is None
    (done / "summary.json").unlink()
    capsys.readouterr()
    assert capture.capture(alert=False) == 0 and "already captured" not in capsys.readouterr().out
    assert (done / "summary.json").exists()


def test_an_alert_goes_to_the_configured_command(machine, monkeypatch):
    popped = []
    monkeypatch.setattr(capture, "notify", lambda *a, **k: popped.append(a) or True)
    out = machine / "alert.json"
    (machine / "boot.toml").write_text(f'[alert]\ndesktop = "off"\ncommand = ["sh", "-c", "cat > {out}"]\n'
                                       '[expect]\npaths = [{ path = "/nonexistent/hci*", label = "Bluetooth" }]\n')
    capture.capture(alert=True)
    a = json.loads(out.read_text())
    assert a["severity"] == "high" and a["title"].startswith("Boot ") and "Missing after boot: Bluetooth" in a["body"]
    assert popped == []   # desktop = "off": something else on the machine already pops it up
    state = json.loads((machine / "state/state.json").read_text())
    assert state["alerted"] == [BOOT_ID]


def test_the_summary_screen(machine):
    capture.capture(alert=False)
    cfg = config.load()
    rows = [{"label": "services", "mark": "warn", "lines": ["user 10/10 up · system 5/6 up · down: bluetooth"]},
            {"label": "devices", "mark": "bad", "lines": ["✗ Bluetooth"]}]
    text = summary.render(capture.this_boot(BOOT_ID), True, cfg, color=False, width=120, rows=rows)
    assert "\033[" not in text
    assert "power-on → desktop 104.5 s   (firmware 28.9 s · kernel 68.5 s · services 3.1 s · desktop 3.4 s after)" in text
    assert "FINDINGS    HIGH  Kernel phase took 68.5 s" in text
    assert "  ! services    user 10/10 up" in text and "  ✗ devices     ✗ Bluetooth" in text
    assert "NEXT        power-drain it" in text


def test_list_and_show(machine, capsys):
    capture.capture(alert=False)
    capsys.readouterr()
    assert main(["list"]) == 0
    out = capsys.readouterr().out
    assert "879e3802 3.9.8 20261208.2" in out and "68.5" in out
    assert main(["show"]) == 0 and capsys.readouterr().out.startswith("# Boot review")
    assert main(["show", "deadbeef"]) == 1


# ---- the startup inventory ------------------------------------------------------------------------------------------


def test_the_inventory_reads_local_startup_off_the_machine(tmp_path, monkeypatch):
    monkeypatch.setattr(journal, "run", lambda args, timeout=60, stdin=None: "")
    monkeypatch.setenv("BASHOS_BOOT_DATA", str(tmp_path / "data"))
    root, home = tmp_path / "root", tmp_path / "home"
    sysd = root / "etc/systemd/system"
    (sysd / "sysinit.target.wants").mkdir(parents=True)
    (sysd / "mt7927-firmware-path.service").write_text(
        "[Unit]\nDescription=Add /etc/firmware to the firmware search path\n[Service]\nType=oneshot\n"
        "ExecStart=/bin/sh -c 'printf %%s /etc/firmware > /sys/module/firmware_class/parameters/path'\n")
    os.symlink("../mt7927-firmware-path.service", sysd / "sysinit.target.wants/mt7927-firmware-path.service")
    (root / "etc/systemd/journald.conf.d").mkdir(parents=True)
    (root / "etc/systemd/journald.conf.d/zz-retention.conf").write_text("[Journal]\nSystemMaxUse=20G\n")
    (root / "etc/fstab").write_text("# comment\nUUID=abc /var/mnt/llm ext4 defaults,noatime,nofail 0 2\n")
    (root / "etc/sddm.conf.d").mkdir(parents=True)
    (root / "etc/sddm.conf.d/zz-steamos-autologin.conf").write_text("[Autologin]\nSession=plasma.desktop\n")
    (root / "var/lib/systemd/linger").mkdir(parents=True)
    (root / "var/lib/systemd/linger/deck").touch()
    user = home / ".config/systemd/user"
    (user / "default.target.wants").mkdir(parents=True)
    (user / "twindash-triage.service").write_text("[Unit]\nDescription=journal triage\n[Service]\n"
                                                  "ExecStart=/usr/bin/python3 -m twindash triage run\n")
    os.symlink("../twindash-triage.service", user / "default.target.wants/twindash-triage.service")
    (user / "journal-archive.service").write_text("[Unit]\nDescription=archive\n[Service]\nExecStart=/usr/bin/python3 a.py\n")
    (user / "journal-archive.timer").write_text("[Timer]\nOnStartupSec=5min\nOnCalendar=hourly\n")
    (home / ".config/containers/systemd").mkdir(parents=True)
    (home / ".config/containers/systemd/ollama.container").write_text(
        "[Container]\nImage=docker.io/ollama/ollama@sha256:abc\nPublishPort=127.0.0.1:11434:11434\n")
    cfg = config.load(tmp_path / "none.toml")
    cfg["screen"]["windows"] = [{"name": "monitors", "kind": "browser", "slot": "left",
                                 "tabs": [{"name": "Grafana", "url": "http://127.0.0.1:3003/"}]}]
    doc = inventory.document(cfg, root=root, home=home)
    assert doc.startswith("# Startup: ") and "\n> What starts at boot" in doc
    assert "| `mt7927-firmware-path.service` | Add /etc/firmware to the firmware search path | sysinit.target |" in doc
    assert "- `etc/systemd/journald.conf.d/zz-retention.conf`" in doc
    assert "| `/var/mnt/llm` | UUID=abc | ext4 | defaults,noatime,nofail |" in doc
    assert "SDDM logs in `(default user)` to `plasma.desktop`" in doc and "nobody" not in doc and "`deck`" in doc
    assert "| `twindash-triage.service` | journal triage | default.target | `python3` |" in doc
    assert "| `journal-archive.service` | archive | timer (5min after the manager starts, hourly) | `python3` |" in doc
    assert "| `ollama` | docker.io/ollama/ollama | 127.0.0.1:11434:11434 | on demand / by a timer |" in doc
    assert "- **monitors** (browser, left): Grafana" in doc


# ---- the user-level install (no OS layer) ---------------------------------------------------------------------


def test_install_writes_the_layers_units_pointing_at_this_checkout(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("BASHOS_BOOT_CONFIG", str(tmp_path / ".config/bashos/boot.toml"))
    calls = []
    monkeypatch.setattr(journal, "call", lambda args, timeout=60: calls.append(args[2:]) or 0)
    root = config.source_root()
    assert root is not None
    assert install.install(dry_run=True) == 0 and not (tmp_path / ".config").exists()
    assert install.install() == 0
    units = tmp_path / ".config/systemd/user"
    review = (units / "bashos-boot-review.service").read_text()
    assert review.startswith(install.MARK) and f"ExecStart={root}/bin/bashos boot capture" in review
    assert "/usr/local/bin" not in (units / "bashos-boot-screen.service").read_text()
    assert (tmp_path / ".config/bashos/boot.toml").read_text() == (root / "os/config/boot.toml").read_text()
    assert ["enable", "bashos-boot-review.timer"] in calls and ["enable", "bashos-boot-screen.service"] in calls
    (tmp_path / ".config/bashos/boot.toml").write_text("# mine\n")
    capsys.readouterr()
    install.install()
    out = capsys.readouterr().out
    assert out.count("unchanged") == 3 and "kept" in out
    assert (tmp_path / ".config/bashos/boot.toml").read_text() == "# mine\n"
    install.install(uninstall=True)
    assert not list(units.glob("bashos-boot-*")) and (tmp_path / ".config/bashos/boot.toml").exists()


def test_bin_bashos_runs_boot_without_a_virtualenv(tmp_path):
    import subprocess

    root = config.source_root()
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "VIRTUAL_ENV")}
    env["PATH"] = "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"
    p = subprocess.run(["bash", str(root / "bin/bashos"), "boot", "--help"], capture_output=True, text=True, env=env)
    assert p.returncode == 0 and "bashos boot — what happened at boot" in p.stdout
