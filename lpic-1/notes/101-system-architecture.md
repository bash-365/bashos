# Topic 101: System Architecture

> Exam 101, 8 questions: find out what hardware a machine has, follow it from the firmware to the login prompt, and change its target or shut it down.

This topic elsewhere: the quest [The First Light](https://it-journey.dev/quests/0010/paladins-oath-01-the-first-light/), the business guide [Servers you can rebuild on purpose](https://www.bash-365.com/tools/business/servers-you-can-rebuild/), and the satire [The commands that left your server](https://lifehacker.dev/hacks/linux-exam-commands-that-left-your-server/).

## 101.1 Determine and configure hardware settings

Weight 2 · [lab](../labs/101.1-hardware/task.md)

The firmware (BIOS or UEFI) has the settings for integrated devices: switch off what you do not use, such as a serial port, and choose the boot order. Linux shows what is left in three virtual filesystems:

| Directory | What it shows |
| --- | --- |
| `/proc/` | Processes and the kernel's view: `/proc/cpuinfo`, `/proc/meminfo`, `/proc/interrupts`, `/proc/ioports`, `/proc/dma`, `/proc/cmdline` |
| `/sys/` | sysfs: devices, drivers and buses as a tree. Some values can be changed by writing to them |
| `/dev/` | Device files. udev creates them when the kernel reports a device; its rules are in `/etc/udev/rules.d/` |

D-Bus is a message bus. Services and desktops use it to tell each other about events, for example that a USB stick was plugged in.

| Command | What it does |
| --- | --- |
| `lspci` | Lists PCI devices. `-k` adds the driver, `-v` details, `-nn` the IDs |
| `lsusb` | Lists USB devices. `-t` shows them as a tree, `-v` details |
| `lsmod` | Lists the loaded kernel modules, with their size and users. The source is `/proc/modules` |
| `modinfo NAME` | Describes a module and its options |
| `modprobe NAME` | Loads a module, and first the modules it depends on. `-r` removes it |
| `insmod FILE`, `rmmod NAME` | Load a file, or remove a module, without looking at dependencies |

Files in `/etc/modprobe.d/` hold options (`options snd_hda_intel power_save=1`) and stop automatic loading (`blacklist pcspkr`). `/etc/modules-load.d/` names modules to load at every boot. A module that needs both gets two files:

```bash
echo loop | sudo tee /etc/modules-load.d/loop.conf                     # load it at every boot
echo 'options loop max_loop=16' | sudo tee /etc/modprobe.d/loop.conf   # with this option
```

Disks: `/dev/sda` is the first SATA, SAS or USB disk, `/dev/nvme0n1` an NVMe disk, `/dev/vda` a virtual one and `/dev/sr0` an optical drive. Partitions are `/dev/sda1` and `/dev/nvme0n1p1`.

**Easy to mix up:** lsmod lists what is loaded, modinfo describes one module, and modprobe loads it.

## 101.2 Boot the system

Weight 3 · [lab](../labs/101.2-boot/task.md)

1. **Firmware.** BIOS runs the code in the first sector (the MBR) of the boot disk. UEFI starts a file from the EFI System Partition, and remembers its boot entries in the firmware (`efibootmgr`).
2. **Bootloader.** GRUB 2 loads the kernel and the initramfs, and passes the kernel its options.
3. **Kernel.** It sets up memory and drivers, and unpacks the initramfs: a small temporary root filesystem with the drivers for the real one.
4. **init.** The kernel starts process 1, which starts everything else.

| init | How it works |
| --- | --- |
| SysVinit | Runs shell scripts one after the other, for one of the runlevels 0 to 6 |
| systemd | Starts units in parallel, by their dependencies. The standard today |
| Upstart | Reacts to events. Used by Ubuntu until 2015; know the name |

Kernel options worth knowing: `root=` (the root filesystem), `ro`, `quiet`, `init=/bin/bash` (a shell instead of init), `systemd.unit=rescue.target`, `single` or `1`, `mem=`, `maxcpus=`. In GRUB's menu, `e` edits an entry for one boot, and Ctrl+X starts it. `/proc/cmdline` shows the options of this boot.

What happened during the boot:

```bash
dmesg                       # the kernel's messages, from its ring buffer
journalctl -b               # the journal of this boot; -b -1 is the one before
journalctl -k -p err        # only the kernel, only errors and worse
systemctl --failed          # units that did not start
systemd-analyze blame       # which unit took how long
```

Without systemd, look in `/var/log/messages`, `/var/log/syslog` or `/var/log/boot.log`.

## 101.3 Change runlevels / boot targets and shutdown or reboot system

Weight 3 · [lab](../labs/101.3-targets/task.md)

| Runlevel | Meaning | systemd target |
| --- | --- | --- |
| 0 | Halt | `poweroff.target` |
| 1, s, S | Single user, for repairs | `rescue.target` |
| 2 | Multi-user; differs between distributions | `multi-user.target` |
| 3 | Multi-user with network, text login | `multi-user.target` |
| 4 | Unused | `multi-user.target` |
| 5 | Like 3, with a graphical login | `graphical.target` |
| 6 | Reboot | `reboot.target` |

`emergency.target` is even less than `rescue.target`: only a shell, with the root filesystem read-only.

**SysVinit.** `/etc/inittab` sets the default: `id:3:initdefault:`. The scripts are in `/etc/init.d/`. The directories `/etc/rc0.d` to `/etc/rc6.d` hold links to them: `S20ssh` starts the service in that runlevel, `K20ssh` stops ("kills") it, in the order of the numbers. `init 1` or `telinit 1` changes the runlevel, `telinit q` reads inittab again, and `runlevel` prints the previous and the current one.

**systemd.** Units come from packages in `/usr/lib/systemd/system` (`/lib/systemd/system` on some systems). Your own, and your changes, go in `/etc/systemd/system`, which wins. The settings of systemd itself are files in `/etc/systemd/`, and the defaults of packages are below `/usr/lib/systemd/`.

```bash
systemctl get-default
systemctl set-default multi-user.target     # from the next boot on
systemctl isolate rescue.target             # now
systemctl start|stop|restart|reload|status ssh
systemctl enable|disable ssh                # start it at boot, or not
systemctl mask ssh                          # cannot be started at all
systemctl list-units --type=service
systemctl daemon-reload                     # after changing a unit file
```

**Shutting down.** `shutdown -h now`, `shutdown -r +10 'Kernel update'`, `shutdown -h 23:30`, `shutdown -c` to cancel. `halt`, `poweroff`, `reboot` and `systemctl reboot` act at once. shutdown warns all logged-in users; `wall 'message'` only sends a message. `acpid` is a daemon that reacts to ACPI events, such as the power button.

To end processes properly, services are stopped with SIGTERM first, and with SIGKILL only if they do not react.
