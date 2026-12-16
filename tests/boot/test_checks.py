"""bashos boot's checks, on synthetic journal entries; and its settings."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

from bashos.boot import checks, config, journal

BOOT = Path(__file__).resolve().parents[2] / "src/bashos/boot"


def e(t: float, msg: str, *, kernel: bool = False, ident: str = "app", prio: int = 6, unit: str = "",
      user_unit: str = "", src_unit: str = "", container: bool = False) -> dict:
    return {"t": t, "rt": 1_797_000_000 + t, "prio": prio, "ident": "kernel" if kernel else ident, "kernel": kernel,
            "msg": msg, "unit": unit, "user_unit": user_unit, "src_unit": src_unit, "container": container}


def cfg(**over) -> dict:
    c = config.load(Path("/nonexistent"))
    return config.merge(c, over)


def rules(findings: list[dict]) -> list[str]:
    return [f["rule"] for f in findings]


# ---- the package stays standard-library ---------------------------------------------------------------------------


def test_the_package_imports_only_the_standard_library():
    """bin/bashos runs it with the system python3, before any virtualenv (ADR 0006). dbus-python is the one optional
    extra, imported inside a try where KDE needs it."""
    for f in BOOT.glob("*.py"):
        for node in ast.walk(ast.parse(f.read_text())):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                names = [node.module or ""]
            else:
                continue
            for name in names:
                top = name.split(".")[0]
                assert top in sys.stdlib_module_names or top == "dbus", f"{f.name} imports {name}"


# ---- settings -------------------------------------------------------------------------------------------------------


def test_settings_merge_tables_replace_lists_and_extend_ignores(tmp_path):
    f = tmp_path / "boot.toml"
    f.write_text('[thresholds]\nkernel_s = 30\n[expect]\npaths = [{ path = "/x", label = "X" }]\n'
                 '[ignore]\nloops = ["^mine: "]\n[hints]\nmissing-device = "do the thing"\n')
    c = config.load(f)
    assert c["thresholds"]["kernel_s"] == 30 and c["thresholds"]["gap_s"] == 3        # merged
    assert c["expect"]["paths"] == [{"path": "/x", "label": "X"}]                      # replaced
    assert c["ignore"]["loops"][-1] == "^mine: " and len(c["ignore"]["loops"]) == 2    # added to the built-in
    assert c["hints"]["missing-device"] == "do the thing" and c["hints"]["failed-unit"]
    assert config.load(tmp_path / "missing.toml")["screen"]["windows"] == []


def test_the_shipped_settings_file_parses_and_changes_no_default():
    import tomllib

    shipped = tomllib.loads((BOOT.parents[2] / "os/config/boot.toml").read_text())
    merged = config.merge(config.DEFAULTS, shipped)
    for table in ("expect", "alert", "health"):
        assert merged[table] == config.DEFAULTS[table], table


# ---- the kernel log ------------------------------------------------------------------------------------------------


def test_missing_firmware_is_high_unless_known_harmless():
    entries = [e(70.1, "bluetooth hci0: Direct firmware load for mediatek/mt7927/BT_RAM_CODE_MT6639_2_1_hdr.bin "
                       "failed with error -2", kernel=True) for _ in range(3)]
    entries.append(e(71.0, "r8169 0000:0e:00.0: Direct firmware load for rtl_nic/rtl8127a-1.fw failed with error -2",
                     kernel=True))
    f = checks.check_kernel(entries, cfg(ignore={"firmware": ["rtl_nic/rtl8127a-1.fw"]}))
    fw = next(x for x in f if x["rule"] == "firmware-missing")
    assert fw["severity"] == "high" and "BT_RAM_CODE_MT6639_2_1_hdr.bin ×3" in fw["detail"]
    assert "rtl8127a" not in fw["title"]


GUARD_LINE = "bashos-firmware-guard: not loading btusb: mediatek/mt7927/BT_RAM_CODE_MT6639_2_1_hdr.bin is not loadable"


def test_a_firmware_guard_refusal_is_reported():
    f = checks.check_kernel([e(5.0, GUARD_LINE, kernel=True)], cfg())
    guard = next(x for x in f if x["rule"] == "firmware-guard")
    assert guard["severity"] == "high" and guard["title"] == "Not loaded for missing firmware: btusb"


def record(**fields) -> dict:
    """A `journalctl -o json` record, as the journal prints it."""
    return {"__MONOTONIC_TIMESTAMP": "5000000", "__REALTIME_TIMESTAMP": "1797000005000000", "PRIORITY": "6"} | fields


def test_a_guard_refusal_is_found_as_the_journal_stores_it():
    # A write to /dev/kmsg from userspace: journald moves the "tag:" prefix into SYSLOG_IDENTIFIER.
    rec = record(_TRANSPORT="kernel", SYSLOG_IDENTIFIER="bashos-firmware-guard", PRIORITY="4",
                 MESSAGE=GUARD_LINE.removeprefix("bashos-firmware-guard: "))
    entry = journal.parse_entry(rec)
    assert entry["kernel"] and entry["msg"] == GUARD_LINE and journal.line(entry).endswith(f"kernel: {GUARD_LINE}")
    f = checks.check_kernel([entry], cfg())
    assert next(x for x in f if x["rule"] == "firmware-guard")["title"] == "Not loaded for missing firmware: btusb"
    # the kernel's own lines keep their text
    own = record(_TRANSPORT="kernel", SYSLOG_IDENTIFIER="kernel", MESSAGE="usb 1-6: new full-speed USB device")
    assert journal.parse_entry(own)["msg"] == "usb 1-6: new full-speed USB device"


def test_odd_journal_fields_parse_to_text_and_the_checks_take_them():
    # journalctl -o json: a byte list for a value that isn't printable UTF-8, a list for a field set twice (logger
    # --journald lets any process do that), null for a value over 4 KiB.
    restart = list(b"Scheduled restart job, restart counter is at 3.")
    entries = [journal.parse_entry(record(
        __MONOTONIC_TIMESTAMP=str(int((130 + i * 20) * 1e6)), MESSAGE=restart, PRIORITY=["3", "6"],
        SYSLOG_IDENTIFIER=["systemd", "spoof"], UNIT=["bad.service", "bad.service"], _SYSTEMD_UNIT=list(b"init.scope")))
        for i in range(6)]
    entries.append(journal.parse_entry(record(MESSAGE=None, PRIORITY=None, _COMM=list(b"app\xff"), USER_UNIT=[])))
    for x in entries:
        assert all(isinstance(x[k], str) for k in ("ident", "msg", "unit", "user_unit", "src_unit"))
    assert entries[0]["ident"] == "systemd" and entries[0]["unit"] == "bad.service" and entries[0]["prio"] == 3
    assert entries[-1]["msg"] == "" and entries[-1]["prio"] == 6 and entries[-1]["ident"] == "app\ufffd"
    f, _, _ = checks.check_journal(entries, cfg(), [])
    loops, _ = checks.check_loops(entries, cfg())
    assert "System unit bad.service restarted 6 times" in [x["title"] for x in loops]


def test_a_silent_usb_port_and_a_usb_reset_loop():
    entries = [e(3.4 + i, "usb 1-6: device descriptor read/64, error -110", kernel=True) for i in range(4)]
    entries += [e(60.5, "usb usb1-port6: unable to enumerate USB device", kernel=True)]
    entries += [e(80 + i, "usb 1-6: reset high-speed USB device number 2 using xhci_hcd", kernel=True) for i in range(25)]
    f = checks.check_kernel(entries, cfg())
    enum = next(x for x in f if x["rule"] == "usb-enumeration")
    assert enum["title"] == "USB device at 1-6 failed to enumerate (5 errors)"
    assert next(x for x in f if x["rule"] == "usb-reset-loop")["title"] == "USB device 1-6 was reset 25 times"


# ---- timing ------------------------------------------------------------------------------------------------------


def test_a_slow_kernel_phase_names_where_the_time_went():
    t = {"firmware": 28.9, "loader": 0.6, "kernel": 68.5, "userspace": 3.1, "total": 101.1, "system_ready": 71.6,
         "desktop_ready": 75.0}
    entries = [e(3.4, "usb 1-6: new high-speed USB device", kernel=True),
               e(19.3, "usb 1-6: device descriptor read/64, error -110", kernel=True),
               e(68.0, "Run /init as init process", kernel=True)]
    hist = [{"timing": {"kernel": 4.4, "total": 31.7, "firmware": 23.6}}] * 3
    f, usual, gaps = checks.check_timing(t, hist, cfg()["thresholds"], entries)
    slow = next(x for x in f if x["rule"] == "slow-kernel")
    assert slow["severity"] == "high" and "(usual 4.4 s)" in slow["title"]
    assert "15.9 s before `usb 1-6: device descriptor read/64, error -110`" in slow["detail"]
    assert "boot-regression" in rules(f) and usual["kernel"] == 4.4 and gaps[0][0] > 48


# ---- the journal ------------------------------------------------------------------------------------------------


def test_a_retry_loop_names_the_flatpak_app_behind_it():
    scope = "app-flatpak-io.github.bamr87.Ryuoctl-3115.scope"
    entries = [e(84.6 + 32 * i, "dashboard unavailable: the cooler is not reachable over adb (state: unknown); "
                                "retrying in 30 s", ident="flatpak", src_unit=scope) for i in range(8)]
    f, loops = checks.check_loops(entries, cfg())
    assert loops[0]["source"] == "flatpak (io.github.bamr87.Ryuoctl)" and loops[0]["count"] == 8
    assert f[0]["rule"] == "retry-loop" and "every ~32 s" in f[0]["title"]


def test_a_restart_loop_and_known_noise():
    entries = [e(100 + 10 * i, f"ollama.service: Scheduled restart job, restart counter is at {i}.", ident="systemd",
                 user_unit="ollama.service") for i in range(1, 5)]
    entries += [e(100 + 30 * i, "Can't open dmem \"/dmem.low\" !", ident="foreground_booster") for i in range(10)]
    f, loops = checks.check_loops(entries, cfg())
    assert rules(f) == ["restart-loop"] and "ollama.service restarted 4 times" in f[0]["title"]
    assert not loops   # plasma-foreground-booster's dmem line is on the built-in ignore list


def test_ordering_cycles_floods_and_new_error_patterns():
    entries = [e(2.0, "xe-health.service: Job xe-health.service/start deleted to break ordering cycle starting with "
                      "default.target/start", ident="systemd")]
    entries += [e(120 + i * 0.3, f"container health_status {i}", ident="podman") for i in range(1200)]
    entries += [e(130, "Failed to start foo.service", ident="systemd", prio=3)]
    entries.sort(key=lambda x: x["t"])   # as journal.journal() returns them
    hist = [{"error_patterns": []}] * 3
    f, errs, floods = checks.check_journal(entries, cfg(), hist)
    assert next(x for x in f if x["rule"] == "ordering-cycle")["title"].endswith("xe-health.service/start")
    assert floods["podman"] > 150 and "journal-flood" in rules(f)
    assert "systemd: Failed to start foo.service" in errs and "new-errors" in rules(f)


# ---- what must exist ------------------------------------------------------------------------------------------------


def test_expected_devices_usb_ids_and_mounts(tmp_path):
    (tmp_path / "hci0").mkdir()
    c = cfg(expect={"paths": [{"path": str(tmp_path / "hci*"), "label": "Bluetooth"},
                              {"path": str(tmp_path / "phy*"), "label": "Wi-Fi"}],
                    "usb": [{"id": "046D:C52B", "label": "Unifying"}, {"id": "046d:c548", "label": "Bolt"}],
                    "mounts": [str(tmp_path)]})
    f = checks.check_expected(c, usb={"046d:c52b"})
    assert [x["title"] for x in f] == ["Missing after boot: Wi-Fi", "Missing after boot: Bolt",
                                       f"Not mounted: {tmp_path}"]


def test_a_device_can_carry_its_own_hint():
    from bashos.boot.report import hints_for

    c = cfg(expect={"paths": [{"path": "/nonexistent/hci*", "label": "Bluetooth", "hint": "drain power"},
                              {"path": "/nonexistent/phy*", "label": "Wi-Fi"}]})
    f = checks.check_expected(c, usb=set())
    assert hints_for(f, c["hints"]) == ["drain power", c["hints"]["missing-device"]]


def test_steamos_etc_checks_only_run_on_steamos():
    assert checks.check_etc(cfg(), {}, "debian") == ([], {"dropped": [], "unprotected": []})


def test_keep_list_globs():
    r = checks.glob_re("/etc/systemd/system/*.service")
    assert r.match("/etc/systemd/system/a.service") and not r.match("/etc/systemd/system/x/a.service")
    assert checks.glob_re("/etc/firmware/**").match("/etc/firmware/mediatek/mt7927/x.bin")
    assert checks.glob_re("# a comment") is None
