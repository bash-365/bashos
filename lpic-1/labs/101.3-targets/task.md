---
machines: vm
---
# Change the boot target and plan a reboot

Objective 101.3

1. Make this server boot to a text login with networking, not to a graphical desktop.
2. Make sure that Ctrl+Alt+Del on the keyboard can no longer reboot it. The setting must survive a reboot.
3. Plan a reboot in two hours. Logged-in users must see the message `Kernel update`.
4. In `~/answers`, fill in `runlevel_1`: the systemd target that matches SysVinit's runlevel 1.

Useful: `systemctl`, `shutdown`, systemd.special(7)

Then try single user mode: `sudo systemctl rescue`, in `./lab console` (root's password is `lpic1`).
