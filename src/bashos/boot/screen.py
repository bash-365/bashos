"""`bashos boot screen`: after boot, on the machine's own display, the windows [screen] names (monitors in a browser,
terminals, apps), then the summary on top. bashos-boot-screen.service runs it once per boot.

    1. waits for the desktop, then for every browser tab's check to answer (at most wait_monitors_s)
    2. opens each window as its own transient unit (app-bashos-boot-<name>.service), so it outlives this one
    3. waits for this boot's capture (bashos-boot-review.timer, at most wait_capture_s), then opens the summary
    4. places them: left slot, right slot (stacked), the summary centred and focused

Backends: kde (a one-shot KWin script over D-Bus), hyprland (hyprctl dispatches), plain (any other graphical
session: the windows, unplaced), none (no display, or Steam's Game Mode: nothing opens). The layout is computed
once (`layout`), as fractions of the screen, and only applied by the backend.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

from . import config, journal
from .capture import this_boot
from .health import answers

REPORT_TITLE = "bashos boot report"

FIREFOX_PREFS = {   # a quiet, single-purpose browser: no first-run pages, restore prompts, accounts or telemetry
    "browser.shell.checkDefaultBrowser": False, "browser.aboutwelcome.enabled": False,
    "browser.startup.homepage_override.mstone": "ignore", "startup.homepage_welcome_url": "",
    "startup.homepage_welcome_url.additional": "", "startup.homepage_override_url": "", "browser.startup.page": 0,
    "browser.sessionstore.resume_from_crash": False, "browser.sessionstore.max_resumed_crashes": 0,
    "browser.tabs.warnOnClose": False, "browser.warnOnQuit": False, "browser.newtabpage.enabled": False,
    "datareporting.policy.dataSubmissionPolicyBypassNotification": True,
    "datareporting.healthreport.uploadEnabled": False, "toolkit.telemetry.reportingpolicy.firstRun": False,
    "trailhead.firstrun.didSeeAboutWelcome": True, "signon.rememberSignons": False,
    "browser.translations.automaticallyPopup": False, "app.update.auto": False,
    "browser.toolbars.bookmarks.visibility": "never", "extensions.pocket.enabled": False,
    "browser.ml.chat.enabled": False, "identity.fxaccounts.enabled": False,
    "browser.startup.upgradeDialog.enabled": False, "browser.messaging-system.whatsNewPanel.enabled": False,
    "browser.uitour.enabled": False, "browser.newtabpage.activity-stream.asrouter.userprefs.cfr.addons": False,
    "browser.newtabpage.activity-stream.asrouter.userprefs.cfr.features": False,
    "messaging-system.rsexperimentloader.enabled": False, "app.shield.optoutstudies.enabled": False,
    "app.normandy.enabled": False, "browser.vpn_promo.enabled": False, "browser.preferences.moreFromMozilla": False,
    "browser.startup.homepage_override.buildID": "ignore",
}


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "window"


# ---- the session -------------------------------------------------------------------------------------------------


def session_env() -> dict[str, str]:
    """The graphical session's variables. Started from ssh or a unit, they are only in the user manager."""
    env = dict(os.environ)
    env.setdefault("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
    env.setdefault("DBUS_SESSION_BUS_ADDRESS", f"unix:path={env['XDG_RUNTIME_DIR']}/bus")
    for text in journal.run(["systemctl", "--user", "show-environment"]).splitlines():
        k, _, v = text.partition("=")
        if k in ("WAYLAND_DISPLAY", "DISPLAY", "XDG_CURRENT_DESKTOP", "XDG_SESSION_TYPE", "HYPRLAND_INSTANCE_SIGNATURE"):
            env.setdefault(k, v)
    return env


def backend(cfg: dict, env: dict[str, str]) -> str:
    chosen = cfg["screen"]["backend"]
    if chosen != "auto":
        return chosen
    desk = env.get("XDG_CURRENT_DESKTOP", "").lower()
    if not (env.get("WAYLAND_DISPLAY") or env.get("DISPLAY")) or "gamescope" in desk:
        return "none"
    if "kde" in desk:
        return "kde"
    if "hyprland" in desk or env.get("HYPRLAND_INSTANCE_SIGNATURE"):
        return "hyprland"
    return "plain"


def desktop_ready(be: str, wait_s: float) -> bool:
    t0 = time.time()
    while True:
        if be == "kde":
            ok = journal.run(["systemctl", "--user", "is-active", "plasma-plasmashell.service"]).strip() == "active"
        elif be == "hyprland":
            ok = bool(journal.run(["hyprctl", "version"], timeout=5))
        else:
            ok = True
        if ok or time.time() - t0 >= wait_s:
            return ok
        time.sleep(3)


# ---- what to open -------------------------------------------------------------------------------------------------


def firefox(name: str) -> tuple[list[str], Path] | None:
    """Firefox with a profile of its own (`--class` names the window), Flatpak first. None without Firefox."""
    cls = f"bashos-{slug(name)}"
    if journal.run(["flatpak", "info", "org.mozilla.firefox"], timeout=10):
        prof = config.home() / ".var/app/org.mozilla.firefox" / cls   # the sandbox sees only its own folder
        return ["flatpak", "run", "org.mozilla.firefox", "--new-instance", "--name", cls, "--class", cls,
                "--profile", str(prof)], prof
    if shutil.which("firefox"):
        prof = config.state_dir() / f"firefox-{slug(name)}"
        return ["firefox", "--new-instance", "--name", cls, "--class", cls, "--profile", str(prof)], prof
    return None


def terminal(cfg: dict, be: str, title: str, cls: str, cmd: list[str]) -> list[str]:
    t = cfg["screen"]["terminal"]
    if isinstance(t, list):
        return [a.replace("{title}", title).replace("{class}", cls) for a in t] + cmd
    if be == "kde" or (be == "plain" and shutil.which("konsole")):
        return ["konsole", "--separate", "--hide-menubar", "--hide-tabbar", "-p", f"LocalTabTitleFormat={title}",
                "-p", f"RemoteTabTitleFormat={title}", "-e", *cmd]
    if shutil.which("xdg-terminal-exec"):
        return ["xdg-terminal-exec", f"--app-id={cls}", f"--title={title}", "-e", *cmd]
    if shutil.which("foot"):
        return ["foot", f"--app-id={cls}", f"--title={title}", *cmd]
    return ["xterm", "-class", cls, "-T", title, "-e", *cmd]


def report_command() -> tuple[list[str], dict[str, str]]:
    """The summary, from this same package (the source tree or the installed one)."""
    src = str(Path(__file__).resolve().parents[2])
    return [sys.executable, "-m", "bashos.boot", "summary", "--wait", "--color"], {"PYTHONPATH": src}


def plan(cfg: dict, be: str) -> list[dict]:
    """Every window, in opening order: name, slot, argv, cwd, env, match (class or title), kind, and the browser
    profile and tabs. The summary is always last."""
    out = []
    for w in cfg["screen"]["windows"]:
        name, kind = w["name"], w.get("kind", "app")
        cls = f"bashos-{slug(name)}"
        item = {"name": name, "kind": kind, "slot": w.get("slot", "left" if kind == "browser" else "right"),
                "quiet": bool(w.get("quiet")),
                "cwd": str(config.expand(w["cwd"])) if w.get("cwd") else None, "env": {}, "title": w.get("title", "")}
        if kind == "browser":
            ff = firefox(name)
            urls = [t["url"] for t in w.get("tabs", [])]
            if ff is None:
                item |= {"argv": ["xdg-open", *urls[:1]], "match": {}, "tabs": w.get("tabs", []), "profile": None}
            else:
                item |= {"argv": [*ff[0], *urls], "match": {"class": cls}, "tabs": w.get("tabs", []),
                         "profile": str(ff[1])}
        elif kind == "terminal":
            title = w.get("title") or name
            item |= {"argv": terminal(cfg, be, title, cls, [os.path.expanduser(c) for c in w["command"]]),
                     "match": {"title": title, "class": cls}}
        else:
            m = w.get("match") or slug(name)
            item |= {"argv": [os.path.expanduser(c) for c in w["command"]], "match": {"class": m, "title": m}}
        out.append(item)
    cmd, env = report_command()
    out.append({"name": "report", "kind": "terminal", "slot": "center", "cwd": None, "env": env, "title": REPORT_TITLE,
                "argv": terminal(cfg, be, REPORT_TITLE, "bashos-boot-report", cmd),
                "match": {"title": REPORT_TITLE, "class": "bashos-boot-report"}})
    return out


def layout(items: list[dict], cfg: dict) -> dict[str, tuple[float, float, float, float]]:
    """name → (x, y, width, height) as fractions of the usable screen. Left windows share the left column, right
    windows stack in the rest (the first gets right_split of the height), the summary is centred."""
    s = cfg["screen"]
    left = [i["name"] for i in items if i["slot"] == "left"]
    right = [i["name"] for i in items if i["slot"] == "right"]
    bw = s["browser_width"] if left and right else (1.0 if left else 0.0)
    out: dict[str, tuple[float, float, float, float]] = {}
    for k, n in enumerate(left):
        out[n] = (0.0, k / len(left), bw, 1 / len(left))
    if right:
        heights = [1.0] if len(right) == 1 else [s["right_split"]] + [(1 - s["right_split"]) / (len(right) - 1)] * (len(right) - 1)
        y = 0.0
        for n, h in zip(right, heights, strict=True):
            out[n] = (bw, y, 1 - bw, h)
            y += h
    rw, rh = s["report_size"]
    for i in items:
        if i["slot"] == "center":
            out[i["name"]] = ((1 - rw) / 2, (1 - rh) / 2, rw, rh)
    return out


# ---- placing them ------------------------------------------------------------------------------------------------

KWIN_JS = """// bashos boot screen: place its windows once (loaded, run and unloaded by bashos/boot/screen.py)
const place = %s;
const area = workspace.clientArea(KWin.MaximizeArea, workspace.activeScreen, workspace.currentDesktop);
let focus = null;
for (const w of workspace.windowList()) {
    if (!w.normalWindow) continue;
    const cap = w.caption || "", cls = ((w.resourceClass || "") + " " + (w.resourceName || "")).toLowerCase();
    for (const p of place) {
        if ((p.cls && cls.indexOf(p.cls) >= 0) || (p.title && cap.indexOf(p.title) >= 0)) {
            if (w.setMaximize) w.setMaximize(false, false);
            w.frameGeometry = {x: area.x + Math.round(area.width * p.x), y: area.y + Math.round(area.height * p.y),
                               width: Math.round(area.width * p.w), height: Math.round(area.height * p.h)};
            if (p.focus) focus = w;
            break;
        }
    }
}
if (focus) workspace.activeWindow = focus;
"""


def kwin_script(items: list[dict], geo: dict) -> str:
    place = []
    for i in items:
        if i["name"] in geo and i["match"]:
            x, y, w, h = geo[i["name"]]
            place.append({"cls": i["match"].get("class", "").lower(), "title": i["match"].get("title", ""),
                          "x": round(x, 4), "y": round(y, 4), "w": round(w, 4), "h": round(h, 4),
                          "focus": i["slot"] == "center"})
    return KWIN_JS % json.dumps(place)


def arrange_kde(items: list[dict], cfg: dict, env: dict[str, str]) -> str:
    js = Path(env["XDG_RUNTIME_DIR"]) / "bashos-boot-screen.js"
    js.write_text(kwin_script(items, layout(items, cfg)))
    try:
        import dbus  # noqa: PLC0415 — the system's dbus-python; KDE desktops ship it
    except ImportError:
        return arrange_kde_qdbus(js)
    try:
        os.environ.setdefault("DBUS_SESSION_BUS_ADDRESS", env["DBUS_SESSION_BUS_ADDRESS"])
        bus = dbus.SessionBus()
        scripting = bus.get_object("org.kde.KWin", "/Scripting")
        # KWin overloads these (loadScript(path) and loadScript(path, name)): name the signature, or dbus-python
        # picks the first one it introspects
        scripting.unloadScript("bashos-boot-screen", dbus_interface="org.kde.kwin.Scripting", signature="s")
        sid = scripting.loadScript(str(js), "bashos-boot-screen", dbus_interface="org.kde.kwin.Scripting", signature="ss")
        bus.get_object("org.kde.KWin", f"/Scripting/Script{sid}").run(dbus_interface="org.kde.kwin.Script")
        time.sleep(1)
        scripting.unloadScript("bashos-boot-screen", dbus_interface="org.kde.kwin.Scripting", signature="s")
        return "placed (KWin)"
    except dbus.DBusException as e:
        return f"not placed: {e.get_dbus_message()}"


def arrange_kde_qdbus(js: Path) -> str:
    q = shutil.which("qdbus6") or shutil.which("qdbus")
    if not q:
        return "not placed: no dbus-python or qdbus"
    journal.run([q, "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting.unloadScript", "bashos-boot-screen"])
    sid = journal.run([q, "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting.loadScript", str(js),
                       "bashos-boot-screen"]).strip()
    if not sid.isdigit():
        return "not placed: KWin refused the script"
    journal.run([q, "org.kde.KWin", f"/Scripting/Script{sid}", "org.kde.kwin.Script.run"])
    time.sleep(1)
    journal.run([q, "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting.unloadScript", "bashos-boot-screen"])
    return "placed (KWin)"


def hypr_batch(items: list[dict], geo: dict, clients: list[dict], monitor: dict) -> str:
    """hyprctl --batch commands that float each window and set its size and position on the focused monitor."""
    res = monitor.get("reserved") or [0, 0, 0, 0]                      # left, top, right, bottom
    scale = monitor.get("scale") or 1
    ax, ay = monitor["x"] + res[0], monitor["y"] + res[1]
    aw = monitor["width"] / scale - res[0] - res[2]
    ah = monitor["height"] / scale - res[1] - res[3]
    cmds, focus = [], ""
    for i in items:
        if i["name"] not in geo or not i["match"]:
            continue
        m = i["match"]
        c = next((c for c in clients if (m.get("class") and m["class"].lower() in (c.get("class") or "").lower())
                  or (m.get("title") and m["title"] in (c.get("title") or ""))), None)
        if not c:
            continue
        x, y, w, h = geo[i["name"]]
        a = f"address:{c['address']}"
        cmds += [f"dispatch setfloating {a}", f"dispatch resizewindowpixel exact {round(aw * w)} {round(ah * h)},{a}",
                 f"dispatch movewindowpixel exact {round(ax + aw * x)} {round(ay + ah * y)},{a}"]
        if i["slot"] == "center":
            focus = f"dispatch focuswindow {a}"
    return "; ".join(cmds + ([focus] if focus else []))


def arrange_hyprland(items: list[dict], cfg: dict) -> str:
    try:
        clients = json.loads(journal.run(["hyprctl", "clients", "-j"]) or "[]")
        mons = json.loads(journal.run(["hyprctl", "monitors", "-j"]) or "[]")
    except json.JSONDecodeError:
        return "not placed: hyprctl gave no JSON"
    mon = next((m for m in mons if m.get("focused")), mons[0] if mons else None)
    if not mon:
        return "not placed: no monitor"
    batch = hypr_batch(items, layout(items, cfg), clients, mon)
    if batch:
        journal.run(["hyprctl", "--batch", batch])
    return "placed (Hyprland)"


# ---- opening them -------------------------------------------------------------------------------------------------


def launch(item: dict, env: dict[str, str], restart: bool = True) -> bool:
    """A window as its own transient unit, so it outlives the service that opened it."""
    unit = f"app-bashos-boot-{slug(item['name'])}.service"
    if journal.run(["systemctl", "--user", "is-active", unit]).strip() == "active":
        if not restart:
            return True
        journal.run(["systemctl", "--user", "stop", unit], timeout=30)
    journal.run(["systemctl", "--user", "reset-failed", unit])
    args = ["systemd-run", "--user", "--collect", "--quiet", f"--unit={unit}", "--property=Type=exec",
            f"--description=bashos boot screen: {item['name']}"]
    if item.get("cwd"):
        args.append(f"--working-directory={item['cwd']}")
    args += [f"--setenv={k}={v}" for k, v in item.get("env", {}).items()]
    if item.get("quiet"):   # an app that logs every frame would push older boots out of the journal
        args += ["--property=StandardOutput=null", "--property=StandardError=null"]
    return journal.call([*args, "--", *item["argv"]], timeout=30) == 0


def browser_pids(cls: str) -> list[int]:
    """The browser's main process. Flatpak moves it into a scope of its own, so its transient unit ends as soon as
    `flatpak run` returns and can't tell whether the window is still open."""
    out = journal.run(["pgrep", "-af", f"firefox(-bin)? .*--class {cls}( |$)"])
    return [int(text.split()[0]) for text in out.splitlines() if text.split() and "-contentproc" not in text]


def close_browser(cls: str) -> None:
    for pid in browser_pids(cls):
        try:
            os.kill(pid, 15)
        except OSError:
            pass
    t0 = time.time()
    while browser_pids(cls) and time.time() - t0 < 20:   # the profile stays locked until it has exited
        time.sleep(1)


def write_profile(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    (path / "user.js").write_text("// written by bashos boot screen\n" + "".join(
        f"user_pref({json.dumps(k)}, {json.dumps(v)});\n" for k, v in FIREFOX_PREFS.items()))


def describe(item: dict, up: int | None = None) -> str:
    if item["kind"] == "browser":
        tabs = item.get("tabs", [])
        return (f"browser · {item['name']} ({len(tabs)} tabs" + (f", {up} answering at open" if up is not None else "")
                + "): " + ", ".join(t["name"] for t in tabs))
    if item["name"] == "report":
        return "terminal · the boot report (this window)"
    return f"{item['kind']} · {item.get('title') or item['name']}: {' '.join(item['argv'][-4:])}"


def cmd_screen(force: bool = False, wait: bool = True, only: str | None = None) -> int:
    cfg = config.load()
    if not cfg["screen"]["enabled"]:
        print("bashos boot screen: off ([screen] enabled = false)")
        return 0
    env = session_env()
    be = backend(cfg, env)
    info = journal.boot_info()
    state_file = config.state_dir() / "screen.json"
    st = journal.load_json(state_file)
    if st.get("boot_id") == info["boot_id"] and not force:
        print(f"already shown this boot ({st.get('at')}); --force opens it again")
        return 0
    if be == "none":
        print("no graphical session to open windows in (or Steam's Game Mode): nothing to open")
        return 0
    if not desktop_ready(be, cfg["screen"]["wait_desktop_s"] if wait else 0):
        print(f"the {be} desktop isn't up: nothing opened")
        return 0
    opened = st.get("opened", {}) if st.get("boot_id") == info["boot_id"] else {}
    st = {"boot_id": info["boot_id"], "at": datetime.now().strftime("%H:%M:%S"), "backend": be, "opened": opened}
    journal.save_json(state_file, st)
    items = plan(cfg, be)
    run_env = dict(env)

    def arrange() -> str:
        return {"kde": lambda: arrange_kde(items, cfg, run_env), "hyprland": lambda: arrange_hyprland(items, cfg)} \
            .get(be, lambda: "not placed (no layout for this desktop)")()

    windows = [i for i in items if i["name"] != "report" and only in (None, i["name"])]
    for item in windows:
        up = None
        if item["kind"] == "browser":
            checks = [t.get("check") or t["url"] for t in item.get("tabs", [])]
            t0 = time.time()
            while wait and time.time() - t0 < cfg["screen"]["wait_monitors_s"] and not all(answers(u) for u in checks):
                time.sleep(5)
            up = sum(1 for u in checks if answers(u))
            if item.get("profile"):
                write_profile(Path(item["profile"]))
                cls = item["match"]["class"]
                if browser_pids(cls):
                    close_browser(cls)
        if launch(item, run_env):
            st["opened"][item["name"]] = describe(item, up)
        journal.save_json(state_file, st)
    if windows:
        time.sleep(8)          # let the windows map before placing them
        st["layout"] = arrange()
    if only in (None, "report"):
        t0 = time.time()
        while wait and time.time() - t0 < cfg["screen"]["wait_capture_s"] and not this_boot(info["boot_id"]):
            time.sleep(5)
        report = items[-1]
        if launch(report, run_env):
            st["opened"]["report"] = describe(report)
        journal.save_json(state_file, st)
        time.sleep(3)
        st["layout"] = arrange()
    journal.save_json(state_file, st)
    print(f"bashos boot screen ({be}): {len(st['opened'])} window(s) open; {st.get('layout', '')}")
    return 0
