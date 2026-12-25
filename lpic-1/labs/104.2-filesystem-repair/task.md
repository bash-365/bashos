---
machines: vm
---
# Check, repair and tune filesystems

Objective 104.2

`/dev/vdb` held an ext4 filesystem with 4 KiB blocks. It no longer mounts, because its primary superblock was overwritten.

1. Repair it with a backup superblock. Then copy the file `survivor.txt` from it to your home directory.
2. Tune the ext4 filesystem on `/dev/vdc`: the label `archive`, a check after every 30 mounts, and 1 % of its blocks reserved for root.
3. In `~/answers`, fill in:
   - `largest`: the directory directly below `/usr` that takes the most space, as a full path
   - `inodes`: how many inodes the root filesystem has

Useful: `dumpe2fs`, `mke2fs -n` (it only shows what it would do), `e2fsck -b`, `tune2fs`, `du`, `df`
