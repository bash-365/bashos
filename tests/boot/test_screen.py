"""bashos boot screen: which desktop, what opens, where it goes. Nothing is launched: the plan, the layout and the
backend scripts are pure."""

from __future__ import annotations

import json

import pytest

from bashos.boot import config, screen

WINDOWS = [
    {"name": "monitors", "kind": "browser", "slot": "left",
     "tabs": [{"name": "Grafana", "url": "http://127.0.0.1:3003/d/x", "check": "http://127.0.0.1:3003/api/health"},
              {"name": "Harness Console", "url": "http://127.0.0.1:4001/"}]},
    {"name": "tui", "kind": "terminal", "title": "xe terminal UI", "command": ["python3", "-m", "twindash", "session"],
     "cwd": "~/.local/share/twindash"},
    {"name": "podman", "kind": "app", "command": ["flatpak", "run", "io.podman_desktop.PodmanDesktop"],
     "match": "podman", "quiet": True},
]


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(screen, "firefox", lambda name: (["firefox", "--class", f"bashos-{name}"], tmp_path / "prof"))
    c = config.load(tmp_path / "none.toml")
    c["screen"]["windows"] = WINDOWS
    return c


@pytest.mark.parametrize("env,expected", [
    ({"WAYLAND_DISPLAY": "wayland-0", "XDG_CURRENT_DESKTOP": "KDE"}, "kde"),
    ({"WAYLAND_DISPLAY": "wayland-1", "XDG_CURRENT_DESKTOP": "Hyprland"}, "hyprland"),
    ({"WAYLAND_DISPLAY": "wayland-1", "HYPRLAND_INSTANCE_SIGNATURE": "abc"}, "hyprland"),
    ({"DISPLAY": ":0", "XDG_CURRENT_DESKTOP": "GNOME"}, "plain"),
    ({"DISPLAY": ":0", "XDG_CURRENT_DESKTOP": "gamescope"}, "none"),   # Steam's Game Mode
    ({}, "none"),
])
def test_the_backend_follows_the_session(cfg, env, expected):
    assert screen.backend(cfg, env) == expected


def test_a_backend_can_be_forced(cfg):
    cfg["screen"]["backend"] = "plain"
    assert screen.backend(cfg, {"XDG_CURRENT_DESKTOP": "KDE", "WAYLAND_DISPLAY": "w"}) == "plain"


def test_the_plan_opens_each_window_then_the_report(cfg, tmp_path):
    items = screen.plan(cfg, "kde")
    assert [i["name"] for i in items] == ["monitors", "tui", "podman", "report"]
    browser, tui, podman, report = items
    assert browser["argv"][-2:] == ["http://127.0.0.1:3003/d/x", "http://127.0.0.1:4001/"]
    assert browser["match"] == {"class": "bashos-monitors"} and browser["slot"] == "left"
    assert tui["argv"][:2] == ["konsole", "--separate"] and "LocalTabTitleFormat=xe terminal UI" in tui["argv"]
    assert tui["argv"][-4:] == ["python3", "-m", "twindash", "session"]
    assert tui["cwd"] == str(tmp_path / ".local/share/twindash") and tui["slot"] == "right"
    assert podman["match"] == {"class": "podman", "title": "podman"} and podman["quiet"] and not tui["quiet"]
    assert report["slot"] == "center" and report["argv"][-5:] == ["-m", "bashos.boot", "summary", "--wait", "--color"]
    assert report["env"]["PYTHONPATH"].endswith("src")


def test_a_custom_terminal_template(cfg):
    cfg["screen"]["terminal"] = ["foot", "--app-id={class}", "--title={title}"]
    tui = screen.plan(cfg, "plain")[1]
    assert tui["argv"][:3] == ["foot", "--app-id=bashos-tui", "--title=xe terminal UI"]


def test_the_layout(cfg):
    geo = screen.layout(screen.plan(cfg, "kde"), cfg)
    assert geo["monitors"] == (0.0, 0.0, 0.56, 1.0)
    assert geo["tui"] == pytest.approx((0.56, 0.0, 0.44, 0.6))
    assert geo["podman"] == pytest.approx((0.56, 0.6, 0.44, 0.4))
    assert geo["report"] == pytest.approx((0.19, 0.07, 0.62, 0.86))


def test_one_side_only_takes_the_whole_width(cfg):
    cfg["screen"]["windows"] = WINDOWS[:1]
    assert screen.layout(screen.plan(cfg, "kde"), cfg)["monitors"] == (0.0, 0.0, 1.0, 1.0)
    cfg["screen"]["windows"] = WINDOWS[1:2]
    assert screen.layout(screen.plan(cfg, "kde"), cfg)["tui"] == (0.0, 0.0, 1.0, 1.0)


def test_the_kwin_script_places_and_focuses(cfg):
    items = screen.plan(cfg, "kde")
    js = screen.kwin_script(items, screen.layout(items, cfg))
    place = json.loads(js.split("const place = ", 1)[1].split(";\n", 1)[0])
    assert {p["cls"] or p["title"] for p in place} >= {"bashos-monitors", "podman"}
    report = next(p for p in place if p["title"] == screen.REPORT_TITLE)
    assert report["focus"] and report["w"] == 0.62
    assert "workspace.activeWindow = focus" in js and "setMaximize(false, false)" in js


def test_the_hyprland_batch_floats_sizes_and_moves(cfg):
    items = screen.plan(cfg, "hyprland")
    clients = [{"address": "0x1", "class": "bashos-monitors", "title": "Grafana"},
               {"address": "0x2", "class": "org.x", "title": "bashos boot report"}]
    monitor = {"x": 0, "y": 0, "width": 3440, "height": 1440, "scale": 1, "reserved": [0, 40, 0, 0]}
    batch = screen.hypr_batch(items, screen.layout(items, cfg), clients, monitor)
    assert "dispatch resizewindowpixel exact 1926 1400,address:0x1" in batch
    assert "dispatch movewindowpixel exact 0 40,address:0x1" in batch
    assert batch.endswith("dispatch focuswindow address:0x2")


def test_the_browser_profile_is_quiet(tmp_path):
    screen.write_profile(tmp_path / "p")
    js = (tmp_path / "p/user.js").read_text()
    assert 'user_pref("identity.fxaccounts.enabled", false);' in js
    assert 'user_pref("browser.aboutwelcome.enabled", false);' in js
