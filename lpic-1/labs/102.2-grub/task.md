---
machines: vm
---
# Configure GRUB 2

Objective 102.2

1. Make the GRUB menu wait 10 seconds.
2. Add the kernel option `panic=30` to every normal boot, next to the options that are already there.
3. Add your own menu entry, `Power off`, that runs GRUB's command `halt`.
4. Write the new configuration to `/boot/grub/grub.cfg`. Do not edit that file by hand: it is generated.

Useful: `/etc/default/grub`, `/etc/grub.d/40_custom`, `update-grub` or `grub-mkconfig -o`

Then see it work: run `sudo reboot` and watch `./lab console`. In the menu, `e` edits an entry for one boot. Try adding `systemd.unit=rescue.target` to its `linux` line.
