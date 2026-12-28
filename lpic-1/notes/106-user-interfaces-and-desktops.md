# Topic 106: User Interfaces and Desktops

> Exam 102, 4 questions: X11 and Wayland, the desktops and remote access to them, and the tools for accessibility.

This topic elsewhere: the quest [The Looking Glass](https://it-journey.dev/quests/0100/paladins-oath-06-the-looking-glass/), the business guide [Accounts, schedules and logs as controls](https://www.bash-365.com/tools/business/accounts-schedules-and-logs/), and the satire [A monitor lab with no monitor](https://lifehacker.dev/tools/bashos-lpic-1-honest-review/).

## 106.1 Install and configure X11

Weight 2 · [lab](../labs/106.1-x11/task.md)

In X11, the **X server** runs where the screen, the keyboard and the mouse are. The programs are its **clients**, and may run on another machine. A **window manager** draws frames and moves windows. A **display manager** (GDM, SDDM, LightDM, the old XDM) shows the graphical login.

`DISPLAY=host:display.screen` tells a program where to go. `:0` is the first display of this machine, and `rocky:0.1` the second screen of the first display on rocky.

Xorg finds most hardware by itself. What you want to change goes into `/etc/X11/xorg.conf`, or better into a small file in `/etc/X11/xorg.conf.d/`. The defaults of packages are in `/usr/share/X11/xorg.conf.d/`.

| Section | About |
| --- | --- |
| `InputClass`, `InputDevice` | Keyboards, mice, touchpads |
| `Device` | Graphics card and driver |
| `Monitor` | Screen: sizes and frequencies |
| `Screen` | Joins a Device and a Monitor; colour depth, resolution |
| `ServerLayout` | Joins screens and input devices |
| `Files`, `Module`, `ServerFlags` | Font paths, modules, options |

```
Section "InputClass"
    Identifier "keyboard"
    MatchIsKeyboard "on"
    Option "XkbLayout" "de"
EndSection
```

`Xorg -configure` writes a complete file to start from. `setxkbmap de` changes the layout until the end of the session, and `localectl set-x11-keymap de` permanently.

**Who may use the display?**

- `xhost +rocky` lets everyone on the host rocky in, `xhost -rocky` ends it, and `xhost +` opens it to the world: do not.
- `xauth` manages secrets (cookies) in `~/.Xauthority`; `xauth list` shows them. Only a program with the right cookie gets in. `ssh -X` sets this up by itself, and encrypts the connection.

Messages of programs in the session are in `~/.xsession-errors`, those of the server in `/var/log/Xorg.0.log`. `xdpyinfo`, `xwininfo` and `xrandr` show details of the display, of a window, and of the resolution.

**Wayland** is the successor of X11. The compositor is server and window manager in one, and programs cannot see each other's windows or keys. Old programs run through Xwayland. `echo $XDG_SESSION_TYPE` says which of the two you have.

## 106.2 Graphical Desktops

Weight 1 · no lab

| Desktop | Toolkit | Known for |
| --- | --- | --- |
| Gnome | GTK | Default of many distributions. Its display manager is GDM |
| KDE Plasma | Qt | Many settings. SDDM |
| Xfce | GTK | Light and classic |
| Others | | LXQt, Cinnamon, MATE |

| Protocol | Use |
| --- | --- |
| X11 | Shows single programs from another machine: `ssh -X host program` |
| XDMCP | Old: a whole login over the network, UDP port 177, not encrypted |
| VNC | Sends the picture of a screen, for all systems. Port 5900 + number of the display |
| RDP | From Microsoft, TCP port 3389. On Linux: xrdp as the server, Remmina and FreeRDP as clients |
| Spice | For virtual machines, with sound, USB and clipboard. Used with QEMU/KVM |

## 106.3 Accessibility

Weight 1 · no lab

| Need | Help |
| --- | --- |
| To see better | High Contrast and Large Print themes, a Screen Magnifier |
| Not to need the screen | A Screen Reader such as Orca, which speaks, or uses a Braille Display (service: `brltty`) |
| No keyboard, or not the hands | An On-Screen Keyboard (Onboard, GOK), Gestures, Voice recognition |

Settings for the keyboard, known together as AccessX:

| Setting | What it does |
| --- | --- |
| Sticky keys | Ctrl, Alt and Shift stay active until the next key, so nobody has to hold two keys |
| Repeat keys | How long a key must be held before it repeats |
| Slow keys | A key counts only after it was held for a while |
| Bounce keys | Ignores a second press of the same key that comes too soon |
| Toggle keys | Makes a sound for Caps Lock and Num Lock |
| Mouse keys | The number pad moves the mouse pointer |
