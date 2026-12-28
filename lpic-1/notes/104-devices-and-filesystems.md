# Topic 104: Devices, Linux Filesystems, Filesystem Hierarchy Standard

> Exam 101, 14 questions: partitions and filesystems, mounting, permissions, links, and where every file belongs. LPI removed 104.4, so there is none.

## 104.1 Create partitions and filesystems

Weight 2 · [Lab 104.1: partitions](../labs/104.1-partitions/task.md) · start with `./lab start 104.1`

| Table | MBR | GPT |
| --- | --- | --- |
| Largest disk | 2 TiB | Practically unlimited |
| Partitions | 4 primary, or 3 and an extended one with logical ones inside (from number 5) | 128 |
| Backup of the table | None | At the end of the disk |
| Types | `83` Linux, `82` swap, `8e` LVM, `ef` EFI | `8300`, `8200`, `8e00`, `ef00` in gdisk |

`fdisk /dev/sdb` works with both: `p` print, `n` new, `d` delete, `t` type, `g` new GPT, `o` new MBR, `w` write, `q` quit without writing. `gdisk` is for GPT, with nearly the same keys. `parted` works with both, writes every change **at once**, and can be used in scripts. `partprobe` tells the kernel about a new table.

!!! warning "Confirm the disk with `lsblk`"
    `parted` writes every change at once. `parted -s /dev/sdb mklabel gpt` destroys the partition table of whatever `/dev/sdb` is today. Run `lsblk` first and match the size and the model.

```bash
lsblk
parted -s /dev/sdb mklabel gpt mkpart data ext4 1MiB 301MiB mkpart old xfs 301MiB 100%     # GPT: each has a name
parted -s /dev/sdc mklabel msdos mkpart primary ext4 1MiB 100%                             # MBR: primary or logical
```

`mkfs -t ext4 /dev/sdb1` is the same as `mkfs.ext4 /dev/sdb1`. `-L` sets a label (`-n` for VFAT). On a partition that had a filesystem before, `mkfs.xfs` and `mkfs.btrfs` need `-f`.

| Filesystem | Remarks |
| --- | --- |
| ext2, ext3, ext4 | ext3 is ext2 with a journal. `mke2fs -t ext4`, `-j` adds a journal, `-m` sets the reserved share |
| XFS | Good with large files. Can grow, but not shrink. The default on Red Hat |
| VFAT | FAT32. USB sticks and the EFI System Partition (the ESP uses FAT32, not exFAT). No Linux permissions. Files end at 4 GiB |
| exFAT | USB sticks and SD cards that need files larger than 4 GiB. No Linux permissions. Not used for the ESP |
| Btrfs | Snapshots, subvolumes, compression, several devices: `mkfs.btrfs /dev/sdb /dev/sdc`, `btrfs subvolume create /mnt/home`, `mount -o compress=zstd` |

Swap: `mkswap /dev/sdb2`, `swapon /dev/sdb2`, `swapon --show`, `swapoff`. In fstab: `UUID=... none swap sw 0 0`. A file works too.

## 104.2 Maintain the integrity of filesystems

Weight 2 · [Lab 104.2: filesystem repair](../labs/104.2-filesystem-repair/task.md) · start with `./lab start 104.2`

```bash
df -h                 # free space of each filesystem; -T with the type
df -i                 # free inodes: they can run out before the space does
du -sh /var/*         # space used by directories; --max-depth=1
```

**ext2, ext3, ext4**

| Command | What it does |
| --- | --- |
| `fsck` | Starts the right program for the filesystem, such as `e2fsck`. `-A` everything in fstab |
| `e2fsck -f`, `-p`, `-y`, `-n` | Check although it is clean; repair without asking what is safe; answer yes; change nothing |
| `e2fsck -b 32768` | Use a backup superblock. `mke2fs -n` and `dumpe2fs` show where they are |
| `tune2fs -l`, `-L`, `-c 30`, `-i 60d`, `-m 1` | Show the settings; label; check after 30 mounts, or 60 days; reserved share |
| `debugfs` | Looks inside a filesystem |

**XFS:** `xfs_repair` checks and repairs (`-n` only checks), `xfs_fsr` reorganises (defragments) a mounted filesystem, `xfs_db` looks inside, `xfs_growfs` grows it. `fsck.xfs` does nothing.

Never repair a mounted filesystem. The sixth field in `/etc/fstab` decides whether a filesystem is checked at boot, and in which order. What e2fsck finds without a name, it puts into `lost+found`.

## 104.3 Control mounting and unmounting of filesystems

Weight 3 · [Lab 104.3: mounting](../labs/104.3-mounting/task.md) · start with `./lab start 104.3`

```bash
mount /dev/sdb1 /mnt                     # -t type, -o ro,noexec
mount -o remount,ro /                    # change the options
mount -a                                 # all of /etc/fstab, except noauto
umount /mnt                              # or umount /dev/sdb1; the command has only one n
lsblk -f                                 # disks as a tree, with filesystem, label and UUID
blkid                                    # labels and UUIDs
findmnt                                  # what is mounted; the source is /proc/mounts
```

`/etc/fstab` has six fields:

```
# device          mount point   type  options          dump  check
UUID=3e6b-...     /home         ext4  defaults,nosuid  0     2
LABEL=STICK       /media/stick  vfat  noauto,user      0     0
```

- Use `UUID=` or `LABEL=`: names such as `/dev/sdb` can change with the next boot.
- Check: `1` for the root filesystem, `2` for the others, `0` for none.
- `defaults` is `rw,suid,dev,exec,auto,nouser,async`.
- `user`: any user may mount it, and only that user unmount it. `users`: any user may do both. Both imply `noexec`, `nosuid` and `nodev`.
- `nofail`: the boot goes on without the device.

Removable media are mounted below `/media/`, or `/run/media/`, and `/mnt` is for mounting by hand. If umount says `target is busy`, `fuser -vm /mnt` or `lsof /mnt` shows who uses it.

A systemd mount unit has the name of its mount point, `srv-data.mount` for `/srv/data`, with `What=`, `Where=`, `Type=` and `Options=` in its section `[Mount]`. systemd also makes such units from fstab.

## 104.5 Manage file permissions and ownership

Weight 3 · [Lab 104.5: permissions](../labs/104.5-permissions/task.md) · start with `./lab start 104.5`

| Permission | r (4) | w (2) | x (1) |
| --- | --- | --- | --- |
| File | Read | Change | Run |
| Directory | List the names | Create and delete files in it | Enter it, and reach the files |

Whether you can delete a file depends on the **directory**, not on the file.

```bash
chmod 640 file            # rw-r-----
chmod u+x,g-w,o= file     # u user, g group, o others, a all
chmod -R g+rX dir         # X: only for directories, and what is already executable
chown lena:staff file     # owner and group; chown :staff, or chgrp staff, only the group
```

| Special bit | Number | On a file | On a directory |
| --- | --- | --- | --- |
| SUID | 4000, `u+s` | Runs with the rights of the owner: `/usr/bin/passwd` | – |
| SGID | 2000, `g+s` | Runs with the rights of the group | New files get the group of the directory |
| Sticky | 1000, `+t` | – | Only owners delete their files: `/tmp` |

ls shows them in place of the x: `rwsr-xr-x`, `rwxr-sr-x`, `rwxrwxrwt`. A capital S or T means that the x is missing.

`umask` takes bits away from new files (666) and directories (777):

| umask | File | Directory |
| --- | --- | --- |
| 022 | 644 | 755 |
| 027 | 640 | 750 |
| 077 | 600 | 700 |

`umask -S` shows it with letters. Set it in `/etc/profile` or `~/.profile`.

The first character of ls -l is the kind: `-` file, `d` directory, `l` link, `b` block device, `c` character device, `p` pipe, `s` socket.

## 104.6 Create and change hard and symbolic links

Weight 2 · [Lab 104.6: links](../labs/104.6-links/task.md) · start with `./lab start 104.6`

| Property | Hard link: `ln old new` | Symbolic link: `ln -s old new` |
| --- | --- | --- |
| What it is | One more name for the same inode | A small file that holds a path |
| Another filesystem | No | Yes |
| Directories | No | Yes |
| The original is deleted | The data stays, until the last name is gone | The link is dead |
| How to see it | `ls -li`: same inode, link count above 1 | `ls -l`: `new -> old` |

A relative path in a symbolic link starts from the directory of the **link**, not from where you are. `ln -sfn new current` replaces a link to a directory. `find / -inum 1234` and `find -samefile f` find all hard links of a file.

`cp` copies the content that a link points to; `cp -d` or `cp -a` copies the link itself. Links have many uses for the administrator: versions of a program behind one name (`/etc/alternatives`), or the services that systemd starts at boot.

## 104.7 Find system files and place files in the correct location

Weight 2 · [Lab 104.7: find files](../labs/104.7-find-files/task.md) · start with `./lab start 104.7`

The Filesystem Hierarchy Standard (FHS):

| Directory | Content |
| --- | --- |
| `/bin`, `/sbin`, `/lib` | Essential programs and libraries. On current systems, links into `/usr` |
| `/boot` | Kernel and boot loader |
| `/dev`, `/proc`, `/sys` | Devices and the kernel's view |
| `/etc` | Configuration of this machine; no programs |
| `/home`, `/root` | Home directories |
| `/media`, `/mnt` | Mount points for removable media, and for temporary use |
| `/opt` | Large add-on packages |
| `/run` | Runtime data since the last boot |
| `/srv` | Data that this machine serves, such as websites |
| `/tmp`, `/var/tmp` | Temporary files; those in `/var/tmp` survive a reboot |
| `/usr` | Programs, libraries, documentation: can be read-only and shared |
| `/usr/local` | What the administrator installed without a package |
| `/var` | Data that changes: `/var/log`, `/var/spool`, `/var/mail`, `/var/lib` |

| Command | What it searches |
| --- | --- |
| `find` | The disk itself, by any property. Slow, and always up to date |
| `locate NAME` | A database: fast, but only as fresh as the last `updatedb` |
| `whereis CMD` | Program, source and manual page, in the standard places. `man -w 5 crontab` is the path of one page |
| `which CMD` | The PATH |
| `type CMD` | What the shell would run: also aliases, functions and builtins |

`/etc/updatedb.conf` keeps places out of the database: `PRUNEPATHS` directories (one line: `PRUNEPATHS="/tmp /var/spool"`), `PRUNEFS` types of filesystems, `PRUNENAMES` names. Run `updatedb` after a change.
