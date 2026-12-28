# Topic 102: Linux Installation and Package Management

> Exam 101, 12 questions: plan a disk, install GRUB, find a missing library, and manage packages with APT, RPM, YUM and Zypper.

## 102.1 Design hard disk layout

Weight 2 · [Lab 102.1: disk layout](../labs/102.1-disk-layout/task.md) · start with `./lab start 102.1`

Everything hangs in one tree. A filesystem on a partition, or on a logical volume, appears at its mount point.

| Mount point | Why it might get its own partition |
| --- | --- |
| `/ (root)` | Must exist. It needs `/etc`, and what is required to boot |
| `/boot` | Kernel, initramfs and GRUB. Needed if GRUB cannot read the root filesystem, or with some encryption. 300 MB to 1 GB |
| `/boot/efi` | The EFI System Partition (ESP) for UEFI: FAT32, 100 to 500 MB |
| `/home` | The data of the users: survives a new installation, and cannot fill the system |
| `/var` | Logs, databases, mail. When it fills up, the rest of the system goes on |
| `/tmp`, `/usr`, `/srv` | Sometimes, for their own limits or mount options |
| swap | Space for memory that is not in use. Not mounted. Hibernation needs at least as much as the RAM |

With BIOS, GRUB is in the MBR and the gap behind it. On a GPT disk, a BIOS needs a small BIOS boot partition for that.

Sample layouts:

| Machine | Typical partitions |
| --- | --- |
| Desktop | ESP 512 MiB at `/boot/efi`, then one ext4 root that fills the rest. `/home` stays on `/` unless several people share the machine |
| Laptop | Like a desktop, plus swap at least as large as RAM if the machine should hibernate |
| Server | ESP, `/boot` 1 GiB, LVM for `/` and a separate `/var` so logs cannot fill the system, swap without hibernation. Data disks mount at `/srv` or `/home` |

**LVM** puts a layer between partitions and filesystems:

```bash
sgdisk -n 1:0:+9G -t 1:8e00 /dev/sdb   # a partition for it, without questions: number, start (0 is the next free place), size; type
pvcreate /dev/sdb1 /dev/sdc1           # physical volumes: the raw material
vgcreate data /dev/sdb1 /dev/sdc1      # a volume group: the pool
lvcreate -n www -L 10G data            # a logical volume: /dev/data/www
lvextend -r -L +5G /dev/data/www       # grow it, with its filesystem
pvs; vgs; lvs                          # short lists; pvdisplay and so on for details
```

## 102.2 Install a boot manager

Weight 2 · [Lab 102.2: GRUB](../labs/102.2-grub/task.md) · start with `./lab start 102.2`

| Feature | GRUB Legacy | GRUB 2 |
| --- | --- | --- |
| Configuration | `/boot/grub/menu.lst`, or `grub.conf` on Red Hat; edited by hand | `/boot/grub/grub.cfg`, or `/boot/grub2/grub.cfg`; generated |
| First disk, first partition | `(hd0,0)` | `(hd0,1)`, `(hd0,msdos1)` or `(hd0,gpt1)` |
| Loads the kernel with | `kernel`, `initrd` | `linux`, `initrd` |

GRUB 2 step by step:

1. Change `/etc/default/grub`: `GRUB_DEFAULT`, `GRUB_TIMEOUT`, `GRUB_CMDLINE_LINUX` (kernel parameters for every boot; those in `GRUB_CMDLINE_LINUX_DEFAULT` not for the recovery mode). Your own entries go in `/etc/grub.d/40_custom`.
2. Generate the configuration: `grub-mkconfig -o /boot/grub/grub.cfg`. Debian has `update-grub` for this; on Red Hat the command is `grub2-mkconfig`.

`grub-install /dev/sda` writes the boot loader itself: with BIOS, to the MBR of the **disk**, not of a partition. With UEFI the same command writes a file to the EFI System Partition, for example `grub-install --target=x86_64-efi --efi-directory=/boot/efi --bootloader-id=debian`. On Red Hat the command is `grub2-install`. You need it after replacing a disk, or when another system has overwritten the boot loader. Install it on a second disk too, and you have a backup boot location.

In the menu, `e` edits an entry and `c` opens GRUB's command line. There, `ls` shows the disks, and `set root=(hd0,gpt2)`, `linux /vmlinuz root=/dev/sda2`, `initrd /initrd.img` and `boot` start a system by hand.

The MBR is the first 512 bytes of a disk: 446 for boot code, 64 for the partition table, and 2 for a signature.

## 102.3 Manage shared libraries

Weight 1 · [Lab 102.3: shared libraries](../labs/102.3-shared-libraries/task.md) · start with `./lab start 102.3`

Libraries are in `/lib`, `/usr/lib`, `/lib64`, `/usr/lib64` and `/usr/local/lib`. `libssl.so.3` is a shared library with its version, `libfoo.a` a static one.

```bash
ldd "$(which ssh)"         # the libraries a program needs, and where they were found
#   libfoo.so.1 => not found
find / -name 'libfoo.so*'  # where is that one? Write its directory into a file:
echo /opt/app/lib | sudo tee /etc/ld.so.conf.d/app.conf
ldconfig                   # rebuild the cache /etc/ld.so.cache, and the links to versions
ldconfig -p                # show the cache
```

To add a directory for everybody, write it into `/etc/ld.so.conf`, or into a file in `/etc/ld.so.conf.d/`, and run `ldconfig`. For one shell or one program, set `LD_LIBRARY_PATH=/opt/app/lib`. It is searched before the cache, and ignored for SUID programs.

## 102.4 Use Debian package management

Weight 3 · [Lab 102.4: Debian packages](../labs/102.4-debian-packages/task.md) · start with `./lab start 102.4`

`dpkg` works with single package files. APT gets packages from repositories, with everything they depend on. The repositories are in `/etc/apt/sources.list` and `/etc/apt/sources.list.d/`:

```
deb http://deb.debian.org/debian trixie main contrib non-free-firmware
```

| Task | Command |
| --- | --- |
| Fetch the package lists | `apt-get update` |
| Upgrade installed packages | `apt-get upgrade`; `dist-upgrade` may also remove packages |
| Install, remove | `apt-get install P`, `apt-get remove P` |
| Remove with the configuration | `apt-get purge P`, `dpkg -P P` |
| Search, show | `apt-cache search WORD`, `apt-cache show P`, `apt-cache depends P` |
| Empty the download cache | `apt-get clean` |
| Install a file | `dpkg -i file.deb`, then `apt-get -f install` if something is missing |
| List packages | `dpkg -l`: `ii` is installed, `rc` removed with configuration left |
| Files of a package | `dpkg -L P` (installed), `dpkg -c file.deb` (a file) |
| Package of a file | `dpkg -S /path` (installed), `apt-file search NAME` (all) |
| Status and details | `dpkg -s P`, `dpkg -I file.deb` |
| Check the files | `dpkg -V P` |
| Ask the setup questions again | `dpkg-reconfigure P` |

`apt` is the friendlier command for people, with the same subcommands. `aptitude` has a full-screen interface.

## 102.5 Use RPM and YUM package management

Weight 3 · [Lab 102.5: RPM and DNF](../labs/102.5-rpm-dnf/task.md) and [Lab 102.5: Zypper](../labs/102.5-zypper/task.md) · start with `./lab start 102.5`

`rpm` is the counterpart of dpkg:

| Task | Command |
| --- | --- |
| Install, upgrade, remove | `rpm -ivh f.rpm`, `rpm -Uvh f.rpm`, `rpm -e P` |
| Upgrade only if installed | `rpm -Fvh f.rpm` |
| List packages | `rpm -qa` |
| Information, files | `rpm -qi P`, `rpm -ql P` |
| Configuration files, documentation | `rpm -qc P`, `rpm -qd P` |
| Package of a file | `rpm -qf /path` |
| Needs, provides | `rpm -qR P`, `rpm -q --provides P` |
| Ask a package file instead | add `-p`: `rpm -qlp f.rpm` |
| Verify | `rpm -V P`: S size, 5 checksum, M mode, U user, G group, T time |
| Check the signature | `rpm -K f.rpm`; `rpm --import KEY` adds a key |
| Unpack without installing | `rpm2cpio f.rpm \| cpio -idv` |

`yum` resolves dependencies. Its settings are in `/etc/yum.conf`, its repositories in `/etc/yum.repos.d/*.repo`:

```ini
[lab]
name=Lab packages
baseurl=https://example.org/repo
enabled=1
gpgcheck=1
```

`yum install`, `remove`, `update`, `search`, `info`, `list installed`, `provides /path` (the package of a file), `repolist`, `reinstall`, `clean all`, `history`. `yumdownloader P` only downloads. On current systems `yum` is a name for `dnf`, which has the same subcommands.

SUSE uses `zypper`: `install` (`in`), `remove` (`rm`), `update` (`up`), `search` (`se`), `info`, `refresh` (`ref`), `repos` (`lr`), `addrepo` (`ar`), `what-provides`. Its repositories are in `/etc/zypp/repos.d/`.

## 102.6 Linux as a virtualization guest

Weight 1 · [Lab 102.6: cloned machine](../labs/102.6-cloned-machine/task.md) · start with `./lab start 102.6`

- **Virtual machine:** has its own kernel, on virtual hardware from a hypervisor (KVM, VMware, Hyper-V, Xen).
- **Linux container:** shares the kernel of the host, and feels like a whole system (LXC, systemd-nspawn).
- **Application container:** the same technique for one application and what it needs (Docker, Podman).
- **Full virtualization** runs an unchanged guest. **Paravirtualization** needs Guest drivers, such as virtio for disks and network cards, and is faster. Guest tools such as `qemu-guest-agent` or `open-vm-tools` let the host shut the guest down cleanly, or read its address.

In a cloud (IaaS), an **instance** is a virtual machine made from an image, **block storage** is a virtual disk that can outlive it, and the network comes with its own firewall rules.

A clone must not keep the identity of its template. Change the SSH host keys (`/etc/ssh/ssh_host_*`), the D-Bus machine ID (`/etc/machine-id`, also linked as `/var/lib/dbus/machine-id`), the hostname, fixed IP addresses, and MAC addresses. `dbus-uuidgen --ensure` or `systemd-machine-id-setup` creates a missing machine ID.

`cloud-init` runs on the first boot of an instance. From its user data it sets the hostname, creates users with their SSH keys, installs packages and grows the disk.
