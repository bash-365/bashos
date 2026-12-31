# Topic 101: System Architecture

> Exam 101, 8 questions: find out what hardware a machine has, follow it from the firmware to the login prompt, and change its target or shut it down.

## 101.1 Determine and configure hardware settings

Weight 2 · [Lab 101.1: hardware](../labs/101.1-hardware/task.md) · start with `./lab start 101.1`

The firmware (BIOS or UEFI) decides which integrated devices the machine even offers to the operating system. Linux then shows what is left, names the disks, and loads the drivers. The path is always the same: hardware, kernel, `/proc` and `/sys`, udev, `/dev`.

```figure
101.1
From the firmware and the buses to a device node that a program can open.
```

### Firmware: BIOS and UEFI

BIOS is the older firmware. You enter its setup with a key such as Del, F2 or F10 during POST, the power-on self-test. UEFI is the firmware on current machines. Its setup can live in the same keys, and Linux can also read some of its state after boot.

Typical firmware jobs for this objective:

- Enable or disable integrated peripherals: serial ports, the onboard sound, a SATA controller, USB, virtualisation extensions.
- Choose the boot order: which disk, USB stick or network card the firmware tries first.
- On UEFI, turn Secure Boot on or off, and keep the boot entries that `efibootmgr` shows.

Linux cannot rewrite every firmware setting. What it can do is show the result. After a UEFI boot, `/sys/firmware/efi` exists. After a BIOS boot, it does not. `/sys/firmware/acpi` holds ACPI tables on both.

A worked check:

```bash
ls /sys/firmware                 # acpi, and efi if this boot used UEFI
test -d /sys/firmware/efi && echo UEFI || echo BIOS
```

### Three virtual filesystems

These directories are not on the disk. The kernel fills them while the machine runs.

| Directory | What it shows |
| --- | --- |
| `/proc/` | Processes and the kernel's view of the machine: `/proc/cpuinfo`, `/proc/meminfo`, `/proc/interrupts`, `/proc/ioports`, `/proc/dma`, `/proc/modules`, `/proc/cmdline` |
| `/sys/` | sysfs: devices, drivers and buses as a tree. Some values can be changed by writing to them |
| `/dev/` | Device files. udev creates them when the kernel reports a device; its rules are in `/etc/udev/rules.d/` |

`/proc/cpuinfo` names each logical processor, its vendor and its model. `/proc/interrupts` lists IRQs: an interrupt request is how a device asks the processor for attention. `/proc/ioports` lists I/O ports, the addresses older hardware uses for commands and data. `/proc/dma` lists DMA channels: direct memory access lets a device move data to memory without the processor copying every byte. `/proc/modules` is the raw list behind `lsmod`. `/proc/cmdline` is the kernel command line of this boot.

A short reading of those files:

```bash
grep -E 'model name|cpu cores' /proc/cpuinfo | sort -u
head /proc/interrupts            # IRQ number, counts per CPU, and the device
head /proc/ioports               # ranges such as 03f8-03ff for the first serial port
cat /proc/dma                    # often only "4: cascade" on a modern machine
head /proc/modules
```

On a machine with no ISA devices, `/proc/ioports` and `/proc/dma` still exist, and many ranges belong to the PCI host bridge or to timers. The exam still expects the names and the ideas: IRQ, I/O port, DMA.

### sysfs, udev, coldplug and hotplug

sysfs is mounted on `/sys`. The useful starting points are `/sys/bus/` (pci, usb, scsi, nvme), `/sys/devices/`, `/sys/class/` (net, block, tty) and `/sys/module/`. A PCI card appears as a directory whose name is its address, for example `/sys/bus/pci/devices/0000:00:03.0`. Files in that directory hold the vendor, the device ID, the IRQ and the driver.

```bash
ls /sys/bus/pci/devices
cat /sys/bus/pci/devices/0000:00:03.0/vendor /sys/bus/pci/devices/0000:00:03.0/device
ls -l /sys/bus/pci/devices/0000:00:03.0/driver
ls /sys/class/net /sys/block
```

udev is the daemon that listens for kernel events. At boot it also walks the devices that are already there: that first pass is **coldplug**. A USB stick plugged in later is **hotplug**. In both cases udev reads sysfs, applies rules, and creates or removes nodes in `/dev`. Rules from a package live in `/usr/lib/udev/rules.d/`. Your own rules go in `/etc/udev/rules.d/` and win. After you change a rule, `udevadm control --reload` reads the files again, and `udevadm trigger` replays events.

D-Bus is a message bus. Services and desktops use it to tell each other about events, for example that a USB stick was plugged in. udev can emit a D-Bus signal; the desktop then mounts the stick under `/media` or `/run/media`.

### Kernel modules

A driver that is not built into the kernel is a module: a file below `/lib/modules/$(uname -r)/`. `lsmod` lists the loaded ones. `modinfo NAME` describes one module and its options. `modprobe NAME` loads a module and first the modules it depends on. `modprobe -r NAME` unloads it and the modules that only it needed. `insmod FILE` loads one `.ko` file and does not resolve dependencies. `rmmod NAME` unloads one module and fails if something still uses it.

| Command | What it does |
| --- | --- |
| `lspci` | Lists PCI devices. `-k` adds the driver, `-v` details, `-nn` the IDs |
| `lsusb` | Lists USB devices. `-t` shows them as a tree, `-v` details |
| `lsmod` | Lists the loaded kernel modules, with their size and users. The source is `/proc/modules` |
| `modinfo NAME` | Describes a module and its options |
| `modprobe NAME` | Loads a module, and first the modules it depends on. `-r` removes it |
| `insmod FILE`, `rmmod NAME` | Load a file, or remove a module, without looking at dependencies |

Files in `/etc/modprobe.d/` hold options (`options snd_hda_intel power_save=1`) and stop automatic loading (`blacklist pcspkr`). A `blacklist` line stops the automatic load from an alias. An explicit `modprobe pcspkr` can still load it. To refuse even that, a rule such as `install pcspkr /bin/true` replaces the load with a command that does nothing. `/etc/modules-load.d/` names modules to load at every boot. A module that needs both gets two files:

```bash
echo loop | sudo tee /etc/modules-load.d/loop.conf                     # load it at every boot
echo 'options loop max_loop=16' | sudo tee /etc/modprobe.d/loop.conf   # with this option
```

`modprobe -c` prints the options and aliases that are in force. `modinfo -p loop` lists the parameters the module accepts.

### PCI, USB and block devices

`lspci` reads the PCI bus: network cards, storage controllers, graphics, USB host controllers. `lsusb` reads USB. `lsblk` reads the kernel's list of block devices: disks, partitions, optical drives. `blkid` prints the filesystem type, label and UUID of each block device that has a filesystem. Topic 104 uses `lsblk` and `blkid` again when you mount those filesystems.

```bash
lspci -nn                        # vendor:device IDs, useful when a driver is missing
lspci -k                         # the kernel driver and the modules that could claim the device
lsusb
lsusb -t                         # hubs and the driver of each interface
lsblk -o NAME,TYPE,SIZE,FSTYPE,MOUNTPOINT
blkid
ls -l /dev/disk/by-uuid /dev/disk/by-id
```

USB IDs look like `1d6b:0002`: vendor, then product. PCI IDs look like `8086:100e`. The names behind the numbers come from `pci.ids` and `usb.ids`.

### Mass storage names

| Type | What it is | Typical device |
| --- | --- | --- |
| NVMe | Flash on PCI Express, the fastest common disk | `/dev/nvme0n1`, partitions `/dev/nvme0n1p1` |
| SATA | The usual spinning disk or SSD on a desktop | `/dev/sda`, partitions `/dev/sda1` |
| SCSI / SAS | Server disks; Linux often still names them like SATA | `/dev/sda` |
| USB | Sticks and external disks | `/dev/sdb` and the like |

`/dev/vda` is a virtio disk in a guest, and `/dev/sr0` an optical drive. `/dev/mmcblk0` is an SD card; its partitions are `/dev/mmcblk0p1`.

The kernel names `/dev/sda` in the order it finds the disks. That order can change. Stable names live under `/dev/disk/`:

| Directory | Name based on |
| --- | --- |
| `/dev/disk/by-id/` | The bus and the disk's own serial, for example `ata-...` or `nvme-...` |
| `/dev/disk/by-uuid/` | The UUID of the filesystem on that disk or partition |
| `/dev/disk/by-path/` | The path through the controller, useful on a server with many identical disks |
| `/dev/disk/by-label/` | The filesystem label, if one was set |

`/etc/fstab` should use `UUID=` or one of these links, not `/dev/sdb1`.

> [!trap] lsmod, modinfo, modprobe
> `lsmod` lists what is loaded. `modinfo` describes one module. `modprobe` loads or unloads it. `insmod` needs a path to a `.ko` file and ignores dependencies.

### Command help

Open a block for the flags, a sample, the traps, and where the manual lives. On the machine, `man command`, `command --help` and sometimes `info command` are the same drill-down.

<details>
<summary>lspci: flags, sample output, traps, and help</summary>

**Syntax:** `lspci [options]`

| Flag | What it does |
| --- | --- |
| `-v`, `-vv` | More detail: IRQ, memory ranges, driver |
| `-k` | The kernel driver in use, and the modules that know this device |
| `-n`, `-nn` | Numeric IDs; `-nn` prints both the name and the numbers |
| `-s [domain:]bus:slot.func` | One device, for example `-s 00:03.0` |
| `-t` | A tree of buses |

Sample, from a small virtual machine:

```
00:00.0 Host bridge: Intel Corporation 440FX - 82441FX PMC [Natoma]
00:01.1 IDE interface: Intel Corporation 82371SB PIIX3 IDE [Natoma/Triton II]
00:02.0 VGA compatible controller: Device 1234:1111
00:03.0 Ethernet controller: Red Hat, Inc. Virtio network device
00:04.0 USB controller: Intel Corporation 82801DB/DBM USB UHCI Controller
```

`lspci -k` adds lines such as `Kernel driver in use: virtio-pci`.

> [!trap] lspci is not lsusb
> A USB stick never appears in `lspci`. The USB *controller* does. The stick itself is `lsusb`.

Help: `man lspci`, `lspci --help`. Manual: [lspci(8)](https://man7.org/linux/man-pages/man8/lspci.8.html).

</details>

<details>
<summary>lsusb: flags, sample output, traps, and help</summary>

**Syntax:** `lsusb [options]`

| Flag | What it does |
| --- | --- |
| `-v` | Descriptors: vendor, product, speed, interfaces. Root sees more |
| `-t` | Tree of buses, ports and drivers |
| `-s bus:device` | One device |
| `-d vendor:product` | Devices with those IDs, for example `-d 1d6b:0002` |

Sample:

```
Bus 001 Device 001: ID 1d6b:0001 Linux Foundation 1.1 root hub
Bus 001 Device 002: ID 0627:0001 Adomax Technology Co., Ltd QEMU USB Tablet
Bus 002 Device 001: ID 1d6b:0002 Linux Foundation 2.0 root hub
Bus 002 Device 003: ID 0781:5567 SanDisk Corp. Cruzer Blade
```

The lab asks for a vendor and product ID in the form `1234:abcd`. That pair is the `ID` field.

> [!trap] Device numbers change
> `Bus 002 Device 003` is not a stable name. The `ID 0781:5567` pair is the hardware identity. The `/dev/sdb` name is a different thing again: that is the block device udev created.

Help: `man lsusb`, `lsusb --help`. Manual: [lsusb(8)](https://man7.org/linux/man-pages/man8/lsusb.8.html). USB in the kernel: [kernel.org USB](https://www.kernel.org/doc/html/latest/driver-api/usb/usb.html).

</details>

<details>
<summary>lsblk: flags, sample output, traps, and help</summary>

**Syntax:** `lsblk [options] [device ...]`

| Flag | What it does |
| --- | --- |
| `-f` | Filesystem, label, UUID, mount point |
| `-o NAME,TYPE,SIZE,FSTYPE,MOUNTPOINT` | Choose the columns |
| `-p` | Full `/dev/...` paths |
| `-d` | Disks only, no partitions |
| `-n` | No heading |

Sample:

```
NAME        TYPE  SIZE FSTYPE MOUNTPOINT
sda         disk   40G
├─sda1      part  512M vfat   /boot/efi
└─sda2      part 39.5G ext4   /
nvme0n1     disk  512G
└─nvme0n1p1 part  512G ext4   /home
sr0         rom  1024M
```

`lsblk` shows the kernel's view. It does not invent a disk that the kernel has not seen. After you plug in USB storage, wait a moment or run `udevadm settle`, then look again.

> [!trap] NVMe partition names
> The first partition of `/dev/nvme0n1` is `/dev/nvme0n1p1`, not `/dev/nvme0n11`. The `p` is required because the disk name already ends in a digit.

Help: `man lsblk`, `lsblk --help`. Manual: [lsblk(8)](https://man7.org/linux/man-pages/man8/lsblk.8.html). UUIDs: [blkid(8)](https://man7.org/linux/man-pages/man8/blkid.8.html).

</details>

<details>
<summary>lsmod: flags, sample output, traps, and help</summary>

**Syntax:** `lsmod`

`lsmod` takes no flags that the exam cares about. It formats `/proc/modules` as three columns: name, size, use count and users.

```
Module                  Size  Used by
snd_hda_intel          53248  1
snd_hda_codec         172032  1 snd_hda_intel
snd_hwdep              16384  1 snd_hda_codec
loop                   32768  0
```

`Used by` of `0` means nothing currently depends on the module, so `modprobe -r` can remove it. A built-in driver never appears here: it is part of the kernel image, and `lsmod` only lists loadable modules.

> [!trap] Empty lsmod
> A container often has an empty module list, because it shares the host kernel and cannot load modules. The practice VM is the honest place to try `modprobe`.

Help: `man lsmod`, `lsmod --help`. Manual: [lsmod(8)](https://man7.org/linux/man-pages/man8/lsmod.8.html). The raw file: [proc_modules](https://man7.org/linux/man-pages/man5/proc.5.html).

</details>

<details>
<summary>modprobe: flags, sample output, traps, and help</summary>

**Syntax:** `modprobe [options] module [parameter=value ...]`

| Flag | What it does |
| --- | --- |
| `-r`, `--remove` | Unload the module and unused dependencies |
| `-v` | Say what it loads |
| `-n` | Dry run: show the actions, change nothing |
| `-c` | Print the configuration from `/etc/modprobe.d/` and the module tree |
| `-a` | Load every module named on the command line |

```bash
sudo modprobe -v loop max_loop=8
# insmod /lib/modules/$(uname -r)/kernel/drivers/block/loop.ko
lsmod | grep loop
sudo modprobe -r loop
```

Options on the command line work for this load only. Permanent options belong in `/etc/modprobe.d/`. Loading at every boot belongs in `/etc/modules-load.d/`.

> [!trap] blacklist is not a lock
> `blacklist pcspkr` stops the automatic load. `modprobe pcspkr` can still load the module. `install pcspkr /bin/true` is the stronger form. `modprobe -r` needs the module name, not a path.

Help: `man modprobe`, `modprobe --help`. Manuals: [modprobe(8)](https://man7.org/linux/man-pages/man8/modprobe.8.html), [modprobe.d(5)](https://man7.org/linux/man-pages/man5/modprobe.d.5.html), [modules-load.d(5)](https://man7.org/linux/man-pages/man5/modules-load.d.5.html), [insmod(8)](https://man7.org/linux/man-pages/man8/insmod.8.html), [rmmod(8)](https://man7.org/linux/man-pages/man8/rmmod.8.html).

</details>

<details>
<summary>modinfo: flags, sample output, traps, and help</summary>

**Syntax:** `modinfo [options] module|file`

| Flag | What it does |
| --- | --- |
| `-p` | Parameters the module accepts |
| `-F field` | One field: `filename`, `license`, `depends`, `parm` |
| `-n` | Only the path of the `.ko` file |
| `-0` | Separate fields with a null byte, for scripts |

```
filename:       /lib/modules/6.1.0-amd64/kernel/drivers/block/loop.ko
alias:          block-major-7-*
license:        GPL
depends:
parm:           max_loop:Maximum number of loop devices
```

`modinfo loop` works for a module that is not loaded. `modinfo /path/to/file.ko` reads a file that is not installed.

> [!trap] Name, not path, for a loaded module
> `lsmod` prints `loop`. `modinfo loop` finds it. `insmod loop` fails, because `insmod` wants a file name.

Help: `man modinfo`, `modinfo --help`. Manual: [modinfo(8)](https://man7.org/linux/man-pages/man8/modinfo.8.html).

</details>

<details>
<summary>udevadm: flags, sample output, traps, and help</summary>

**Syntax:** `udevadm command [options]`

| Command | What it does |
| --- | --- |
| `udevadm info /dev/sda` | sysfs path, device node, and the properties udev stored |
| `udevadm info -a -n /dev/sda` | Walk the device tree: useful when you write a rule |
| `udevadm monitor` | Live kernel and udev events: plug a stick in and watch |
| `udevadm trigger` | Replay events, for example after a new rule |
| `udevadm control --reload` | Read the rules again |
| `udevadm settle` | Wait until the event queue is empty |

```
P: /devices/pci0000:00/0000:00:1f.2/ata1/host0/target0:0:0/0:0:0:0/block/sda
N: sda
S: disk/by-id/ata-VBOX_HARDDISK_VB1234
E: DEVNAME=/dev/sda
E: DEVTYPE=disk
E: ID_BUS=ata
```

A rule is one line of matches and assignments. `KERNEL=="sd*", SUBSYSTEM=="block"` matches disks. `ATTRS{idVendor}=="0781"` matches a USB vendor from sysfs. `SYMLINK+=` adds a name under `/dev`.

> [!trap] Rules directories
> Edit `/etc/udev/rules.d/`, not the files a package owns under `/usr/lib/udev/rules.d/`. A file in `/etc` with the same name replaces the package file.

Help: `man udevadm`, `udevadm --help`. Manuals: [udevadm(8)](https://man7.org/linux/man-pages/man8/udevadm.8.html), [udev(7)](https://man7.org/linux/man-pages/man7/udev.7.html), [systemd udev](https://www.freedesktop.org/software/systemd/man/latest/udev.html). sysfs: [kernel.org sysfs](https://www.kernel.org/doc/html/latest/filesystems/sysfs.html). `/proc`: [kernel.org proc](https://www.kernel.org/doc/html/latest/filesystems/proc.html).

</details>

### Sources for 101.1

- [LPI: LPIC-1 objectives, version 5.0](https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0) and [exam 101](https://www.lpi.org/our-certifications/exam-101-objectives/)
- [proc(5)](https://man7.org/linux/man-pages/man5/proc.5.html), [kernel.org proc](https://docs.kernel.org/filesystems/proc.html), [kernel.org sysfs](https://docs.kernel.org/filesystems/sysfs.html)
- D-Bus: [specification](https://dbus.freedesktop.org/doc/dbus-specification.html)

## 101.2 Boot the system

Weight 3 · [Lab 101.2: boot](../labs/101.2-boot/task.md) · start with `./lab start 101.2`

A PC starts in layers. The firmware finds a bootloader. The bootloader loads the kernel and the initramfs. The kernel mounts the real root filesystem and starts init as process 1. The two firmware paths differ only until the bootloader runs.

```figure
101.2
BIOS/MBR and UEFI/GPT side by side, then GRUB 2, the kernel with its initramfs, and PID 1.
```

### From power-on to the bootloader

1. **Firmware.** POST checks CPU, memory and the boot devices. BIOS runs the code in the first sector (the MBR) of the boot disk. UEFI starts a file from the EFI System Partition, and remembers its boot entries in NVRAM (`efibootmgr`).
2. **Bootloader.** GRUB 2 loads the kernel and the initramfs, and passes the kernel its options. Older names you may still meet: GRUB Legacy, LILO, SYSLINUX.
3. **Kernel.** It sets up memory and drivers, and unpacks the initramfs: a small temporary root filesystem with the drivers for the real one. `initrd` is the older name for the same idea.
4. **init.** The kernel starts process 1, which starts everything else.

How to tell which firmware this boot used:

```bash
test -d /sys/firmware/efi && echo UEFI || echo BIOS
efibootmgr                       # UEFI boot entries; empty or missing on BIOS
ls /boot/efi/EFI                 # the ESP, if it is mounted
ls /boot/grub /boot/grub2        # GRUB's files; the directory depends on the distribution
```

On BIOS, the MBR is 512 bytes: boot code plus the partition table. GRUB's core image sits in the gap after the MBR, or in a BIOS boot partition on a GPT disk. On UEFI, GRUB is a file on the ESP, and the firmware does not read the MBR for boot code.

In GRUB's menu, `e` edits an entry for one boot, and Ctrl+X or F10 starts it. The line that matters begins with `linux` (BIOS) or is the same `linux` line on UEFI. A change there is not saved. Permanent options go in `/etc/default/grub`, then `update-grub` or `grub2-mkconfig`. Topic 102 covers installing GRUB.

### Kernel parameters

The bootloader writes them; `/proc/cmdline` shows what the running kernel received.

| Parameter | What it does |
| --- | --- |
| `root=` | The root filesystem: `root=/dev/sda2`, `root=UUID=...`, `root=LABEL=...` |
| `ro` / `rw` | Mount root read-only first, or read-write. Distributions usually boot `ro`, then remount `rw` after `fsck` |
| `init=` | A different process 1, for example `init=/bin/bash` for a root shell |
| `single`, `1`, `s` | Single-user mode |
| `systemd.unit=` | A different default target, for example `systemd.unit=rescue.target` or `systemd.unit=emergency.target` |
| `quiet` | Hide most kernel messages |
| `nomodeset` | Do not load the graphics driver's kernel mode setting: a rescue trick when the screen stays black |
| `mem=`, `maxcpus=` | Limit RAM, or the number of processors |

A rescue example, typed on the `linux` line in GRUB:

```
linux /vmlinuz-6.1.0-amd64 root=UUID=45a5df20-9006-4297-874b-0987e64825ee ro systemd.unit=rescue.target
```

`init=/bin/bash` skips init entirely. You get a root shell with almost nothing mounted, and you must remount `/` read-write yourself before you can repair a file.

### init: SysVinit, systemd, Upstart

| init | How it works |
| --- | --- |
| SysVinit | Runs shell scripts one after the other, for one of the runlevels 0 to 6 |
| systemd | Starts units in parallel, by their dependencies. The standard today. PID 1 is `systemd` |
| Upstart | Reacts to events. Used by Ubuntu until 2015; know the name |

`ps -p 1 -o comm=` prints the name of process 1. On systemd it is `systemd`. On SysVinit it is `init`.

systemd reads units, not runlevel scripts. It still understands some SysV leftovers: `/etc/init.d/` scripts can be started through a generator, and `telinit 3` is mapped to a target. Topic 101.3 is the detail of those targets.

### Boot logs

What happened during the boot:

```bash
dmesg                       # the kernel's messages, from its ring buffer
dmesg -T                    # human timestamps, if the kernel supports them
dmesg -l err,warn           # only errors and warnings
journalctl -b               # the journal of this boot; -b -1 is the one before
journalctl -k               # only the kernel, this boot
journalctl -k -p err        # only the kernel, only errors and worse
systemctl --failed          # units that did not start
systemd-analyze blame       # which unit took how long
```

Without systemd, look in `/var/log/messages`, `/var/log/syslog` or `/var/log/boot.log`. Debian still writes `/var/log/boot.log` on some installs. The ring buffer is lost at reboot; the journal can keep earlier boots if it is persistent (`/var/log/journal`).

A failed boot often leaves one of three traces: the firmware never found a bootloader, GRUB could not find the kernel or the initramfs, or the kernel could not mount `root=`. `journalctl -xb -p err` is the short list of errors from this boot, with explanations when the journal has them.

> [!trap] /proc/cmdline is not a setting
> You can read `/proc/cmdline`. You cannot write it to change the next boot. The next boot takes its options from GRUB.

### Command help

<details>
<summary>dmesg: flags, sample output, traps, and help</summary>

**Syntax:** `dmesg [options]`

| Flag | What it does |
| --- | --- |
| `-T` | Human-readable timestamps |
| `-H` | Human-readable pager view |
| `-l err,warn` | Filter by level |
| `-k`, `-u` | Kernel messages only, or userspace messages only |
| `-w` | Wait for new messages |
| `-C` | Clear the ring buffer (root) |

```
[    0.000000] Linux version 6.1.0-amd64 ...
[    0.000000] Command line: BOOT_IMAGE=/vmlinuz-6.1.0-amd64 root=UUID=... ro quiet
[    0.124000] pci 0000:00:03.0: [1af4:1000] type 00 class 0x020000
[    1.882000] virtio_net virtio0 eth0: renamed from eth0
[    2.441000] EXT4-fs (sda2): mounted filesystem with ordered data mode
```

The first lines are the firmware memory map, then the command line, then PCI, disks and filesystems. A missing root filesystem often ends with `VFS: Unable to mount root fs`.

> [!trap] dmesg is this boot only
> The ring buffer starts empty at boot. For the previous boot, use `journalctl -k -b -1` if the journal is persistent.

Help: `man dmesg`, `dmesg --help`. Manual: [dmesg(1)](https://man7.org/linux/man-pages/man1/dmesg.1.html). Kernel parameters: [bootparam(7)](https://man7.org/linux/man-pages/man7/bootparam.7.html), [kernel.org parameters](https://www.kernel.org/doc/html/latest/admin-guide/kernel-parameters.html), [systemd kernel command line](https://www.freedesktop.org/software/systemd/man/latest/kernel-command-line.html).

</details>

<details>
<summary>journalctl: flags, sample output, traps, and help</summary>

**Syntax:** `journalctl [options]`

| Flag | What it does |
| --- | --- |
| `-b` | This boot. `-b -1` the previous one, `-b 0` the same as `-b` |
| `-k` | Kernel messages, the journal's form of `dmesg` |
| `-p err` | Priority: `emerg`, `alert`, `crit`, `err`, `warning`, `notice`, `info`, `debug` |
| `-u ssh` | One unit |
| `-x` | Extra explanation lines |
| `-e` | Jump to the end |
| `--since today` | Time window |
| `-o short-iso` | Timestamps you can read |
| `--no-pager` | Write to standard output, useful in a script |

```
Dec 31 08:01:12 debian kernel: Linux version 6.1.0-amd64
Dec 31 08:01:14 debian systemd[1]: Started Journal Service.
Dec 31 08:01:15 debian systemd[1]: Failed to start LSB: ...
```

`journalctl -b -p err --no-pager` is the usual first look after a reboot that "worked" but left a service dead. Combine with `systemctl --failed`.

> [!trap] -b -1 needs an older boot in the journal
> A volatile journal in `/run/log/journal` forgets the previous boot. Persistent storage is `/var/log/journal`. `journalctl --list-boots` shows what is still there.

Help: `man journalctl`, `journalctl --help`. Manuals: [journalctl(1)](https://man7.org/linux/man-pages/man1/journalctl.1.html), [systemd journalctl](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html). Boot stages: [bootup(7)](https://www.freedesktop.org/software/systemd/man/latest/bootup.html). initramfs: [kernel.org initrd](https://www.kernel.org/doc/html/latest/admin-guide/initrd.html). GRUB: [grub-install(8)](https://manpages.debian.org/trixie/grub2-common/grub-install.8.en.html).

</details>

### Sources for 101.2

- [LPI objectives](https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0)
- [bootparam(7)](https://man7.org/linux/man-pages/man7/bootparam.7.html), [kernel.org kernel parameters](https://www.kernel.org/doc/Documentation/admin-guide/kernel-parameters.txt)
- [systemd bootup(7)](https://www.freedesktop.org/software/systemd/man/latest/bootup.html), [bootctl(1)](https://www.freedesktop.org/software/systemd/man/latest/bootctl.html)
- [kernel.org init](https://www.kernel.org/doc/html/latest/admin-guide/init.html), [EFI stub](https://docs.kernel.org/admin-guide/efi-stub.html)
- GRUB: [grub-install(8)](https://manpages.debian.org/trixie/grub2-common/grub-install.8.en.html), [Debian GRUB 2](https://wiki.debian.org/Grub2)

## 101.3 Change runlevels / boot targets and shutdown or reboot system

Weight 3 · [Lab 101.3: targets](../labs/101.3-targets/task.md) · start with `./lab start 101.3`

SysVinit counted states as runlevels 0 to 6. systemd names the same states as targets. Both can change the running system, set the default for the next boot, warn users, and stop processes before the disks go away.

```figure
101.3
Each SysVinit runlevel next to its systemd target, then the shutdown path: wall, stop services, halt or reboot.
```

| Runlevel | Meaning | systemd target |
| --- | --- | --- |
| 0 | Halt | `poweroff.target` |
| 1, s, S | Single user, for repairs | `rescue.target` |
| 2 | Multi-user; differs between distributions | `multi-user.target` |
| 3 | Multi-user with network, text login | `multi-user.target` |
| 4 | Unused | `multi-user.target` |
| 5 | Like 3, with a graphical login | `graphical.target` |
| 6 | Reboot | `reboot.target` |

`emergency.target` is even less than `rescue.target`: only a shell, with the root filesystem read-only. `default.target` is a symlink to the target of the next boot, usually `graphical.target` on a desktop and `multi-user.target` on a server.

`runlevel` prints two letters: the previous runlevel and the current one. `N 5` means "none before, now 5". `3 5` means the machine moved from 3 to 5. systemd maps its current target back to those numbers so old scripts still work.

### SysVinit

`/etc/inittab` sets the default: `id:3:initdefault:`. Other lines in that file start gettys and react to Ctrl+Alt+Del. The scripts are in `/etc/init.d/`. The directories `/etc/rc0.d` to `/etc/rc6.d` hold links to them: `S20ssh` starts the service in that runlevel, `K20ssh` stops ("kills") it, in the order of the numbers. `S` links run when entering the runlevel; `K` links run when leaving it.

`init 1` or `telinit 1` changes the runlevel. `telinit q` reads inittab again. `telinit u` re-executes init. `runlevel` prints the previous and the current one. Debian's `update-rc.d` and Red Hat's `chkconfig` maintained those `S` and `K` links; on a systemd machine `systemctl enable` does that job.

A look at a SysV layout:

```bash
grep initdefault /etc/inittab
ls /etc/init.d
ls /etc/rc3.d
cat /etc/rc3.d/S20ssh            # often a short wrapper; the real script is in init.d
```

### systemd

Units come from packages in `/usr/lib/systemd/system` (`/lib/systemd/system` on some systems). Your own units, and your changes, go in `/etc/systemd/system`, which wins. The settings of systemd itself are files in `/etc/systemd/`, and the defaults of packages are below `/usr/lib/systemd/`.

```bash
systemctl get-default
systemctl set-default multi-user.target     # from the next boot on
systemctl isolate rescue.target             # now
systemctl start|stop|restart|reload|status ssh
systemctl enable|disable ssh                # start it at boot, or not
systemctl mask ssh                          # cannot be started at all
systemctl list-units --type=service
systemctl list-units --type=target
systemctl daemon-reload                     # after changing a unit file
```

`isolate` starts a target and stops units that do not belong to it. It is the systemd form of changing runlevel. `rescue` and `emergency` ask for the root password on the console. From a healthy system, `systemctl rescue` is the same idea as `isolate rescue.target`.

`systemctl set-default` only rewrites the `default.target` symlink. It does not change the running system. Mixing those two commands is a frequent exam trap.

### Warn users, ACPI, and a clean stop

**Shutting down.** `shutdown -h now`, `shutdown -r +10 'Kernel update'`, `shutdown -h 23:30`, `shutdown -c` to cancel. `halt`, `poweroff`, `reboot` and `systemctl reboot` act at once. shutdown warns all logged-in users; `wall 'message'` only sends a message. `wall` reads the text from its arguments or from standard input, and writes it to every terminal of a logged-in user.

`acpid` is a daemon that reacts to ACPI events, such as the power button or a laptop lid. On a systemd machine, `systemd-logind` often handles those keys, and `/etc/systemd/logind.conf` holds `HandlePowerKey=` and `HandleLidSwitch=`. The exam still asks for awareness of `acpid`.

To end processes properly, services are stopped with SIGTERM first, and with SIGKILL only if they do not react. `shutdown` and `systemctl poweroff` do that through PID 1. `kill -9` on a service is the last resort, not the normal path.

Sleep states: `systemctl suspend` keeps RAM powered. `systemctl hibernate` writes RAM to swap and powers off. `systemctl hybrid-sleep` does both. Hibernation needs swap at least as large as RAM.

A planned reboot, with a warning:

```bash
sudo shutdown -r +120 'Kernel update'    # in 120 minutes
who                                      # who will see the wall message
sudo shutdown -c                         # cancel, if the plan changes
```

> [!trap] isolate is not set-default
> `systemctl isolate multi-user.target` changes the machine now. After a reboot it returns to `default.target`. `systemctl set-default multi-user.target` changes the next boots and leaves the current session alone.

### Command help

<details>
<summary>systemctl: flags, sample output, traps, and help</summary>

**Syntax:** `systemctl [options] command [unit ...]`

| Command | What it does |
| --- | --- |
| `get-default` / `set-default TARGET` | Read or write `default.target` |
| `isolate TARGET` | Switch now |
| `rescue`, `emergency` | Short names for those targets |
| `poweroff`, `reboot`, `halt` | Stop the machine |
| `suspend`, `hibernate` | Sleep |
| `status UNIT` | State, PID, and the last journal lines |
| `list-units --type=target` | Targets that are loaded |
| `is-enabled UNIT` | Whether the unit starts at boot |

```
$ systemctl get-default
graphical.target
$ systemctl status ssh
● ssh.service - OpenBSD Secure Shell server
     Loaded: loaded (/lib/systemd/system/ssh.service; enabled)
     Active: active (running)
$ systemctl list-units --type=target --no-pager
UNIT                  LOAD   ACTIVE SUB    DESCRIPTION
multi-user.target     loaded active active Multi-User System
graphical.target      loaded active active Graphical Interface
```

Unit names can omit `.service`. Targets keep `.target`. `systemctl status` returns a non-zero exit code when the unit is not active, which is useful in a script.

> [!trap] enable is not start
> `enable` creates the symlinks for the next boot. `start` runs the unit now. `enable --now` does both. `mask` is stronger than `disable`: even a manual start fails.

Help: `man systemctl`, `systemctl --help`. Manuals: [systemctl(1)](https://man7.org/linux/man-pages/man1/systemctl.1.html), [systemd.special(7)](https://www.freedesktop.org/software/systemd/man/latest/systemd.special.html), [systemd.target(5)](https://www.freedesktop.org/software/systemd/man/latest/systemd.target.html), [systemd(1)](https://www.freedesktop.org/software/systemd/man/latest/systemd.html).

</details>

<details>
<summary>shutdown: flags, sample output, traps, and help</summary>

**Syntax:** `shutdown [options] [time] [message]`

| Flag or time | What it does |
| --- | --- |
| `-h` | Halt or power off after the stop |
| `-r` | Reboot |
| `-H` | Halt without powering off |
| `-P` | Power off |
| `-c` | Cancel a planned shutdown |
| `-k` | Send the warning, do not shut down |
| `now` | At once |
| `+10` | In 10 minutes |
| `23:30` | At that clock time |

```
$ sudo shutdown -r +10 'Kernel update'
Shutdown scheduled for Wed 2026-12-31 12:40:00 UTC, use 'shutdown -c' to cancel.
```

Logged-in users see a wall message at once, then again as the time approaches. New logins may be refused in the last minutes. `shutdown -c` cancels and sends another message.

> [!trap] shutdown without a time
> On current systemd, `shutdown` with no time means `+1`, not `now`. Write `shutdown -h now` when you mean at once. `halt`, `poweroff` and `reboot` are immediate.

Help: `man shutdown`, `shutdown --help`. Manuals: [shutdown(8)](https://man7.org/linux/man-pages/man8/shutdown.8.html), [systemd shutdown](https://www.freedesktop.org/software/systemd/man/latest/shutdown.html), [halt(8)](https://man7.org/linux/man-pages/man8/halt.8.html), [poweroff(8)](https://man7.org/linux/man-pages/man8/poweroff.8.html), [reboot(8)](https://man7.org/linux/man-pages/man8/reboot.8.html).

</details>

<details>
<summary>telinit, runlevel, and wall: flags, sample output, traps, and help</summary>

**`telinit`** changes the SysV runlevel. systemd ships a compatibility `telinit` that maps `0` to poweroff, `6` to reboot, `1` to rescue, and `3` or `5` to the matching targets.

```bash
sudo telinit 1                   # rescue, on SysV or on systemd
sudo telinit q                   # reread inittab, SysV only
runlevel                         # for example: N 5
who -r                           # the same numbers, with a timestamp
```

**`runlevel`** prints the previous and current runlevel from `/var/run/utmp`. `unknown` means the file has no record, which happens in some containers.

**`wall`** writes a message to every logged-in terminal:

```bash
echo 'Reboot at noon' | wall
wall 'Reboot at noon'
wall -n 'Reboot at noon'         # no banner, if the implementation supports -n
```

Only root, or a user in the right group, may write to every terminal. `shutdown` uses the same channel for its warnings.

> [!trap] wall does not reboot
> `wall` only talks. `shutdown` talks and then stops the machine. `telinit 6` reboots without the delay that `shutdown -r +10` gives users.

Help: `man telinit`, `man runlevel`, `man wall`. Manuals: [telinit(8)](https://man7.org/linux/man-pages/man8/telinit.8.html), [runlevel(8)](https://man7.org/linux/man-pages/man8/runlevel.8.html), [wall(1)](https://man7.org/linux/man-pages/man1/wall.1.html), [init(1) on systemd](https://www.freedesktop.org/software/systemd/man/latest/init.html).

</details>

### Sources for 101.3

- [LPI objectives](https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0)
- [systemd.special(7)](https://www.freedesktop.org/software/systemd/man/latest/systemd.special.html): the names of `default.target`, `rescue.target` and the rest
- [bootup(7)](https://www.freedesktop.org/software/systemd/man/latest/bootup.html)
- [FHS 3.0](https://refspecs.linuxfoundation.org/FHS_3.0/fhs/index.html): where `/etc`, `/usr` and `/var` sit
