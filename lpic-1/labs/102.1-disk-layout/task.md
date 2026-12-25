---
machines: vm
---
# Lay out a disk with LVM

Objective 102.1

The second disk, `/dev/vdb`, is empty.

1. Give it a GPT partition table with two partitions:
   - 1: 200 MiB, of the type EFI System
   - 2: the rest, of the type Linux LVM
2. Make partition 2 a physical volume, in a new volume group `data`.
3. Create the logical volume `web` of 400 MiB in it, with an ext4 filesystem, and mount it on `/srv/web`.
4. `web` turns out to be too small. Grow it, and its filesystem, to 800 MiB while it stays mounted.
5. Create the logical volume `swap` of 256 MiB and use it as swap space.

Nothing has to survive a reboot here; lab 104.3 is about that.

Useful: `fdisk` or `gdisk`, `pvcreate`, `vgcreate`, `lvcreate`, `lvextend -r`, `mkswap`, `swapon`, `lsblk`
