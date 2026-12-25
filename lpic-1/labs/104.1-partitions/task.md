---
machines: vm
---
# Create partitions and filesystems

Objective 104.1

`/dev/vdb` and `/dev/vdc` are empty disks.

1. Give `/dev/vdb` a GPT partition table, and three partitions:
   - 1: 500 MiB, ext4, with the label `photos`
   - 2: 600 MiB, XFS, with the label `films`
   - 3: 256 MiB, swap space
2. Give `/dev/vdc` an MBR partition table (`fdisk` calls it `dos`), and two primary partitions:
   - 1: 200 MiB, VFAT
   - 2: the rest, Btrfs
3. Create the Btrfs subvolume `snapshots` at the top of the Btrfs filesystem.

Useful: `fdisk`, `gdisk`, `parted`, `mkfs.*`, `mkswap`, `btrfs subvolume`, `lsblk -f`
