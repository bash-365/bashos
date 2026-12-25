# Interactively: sudo fdisk /dev/vdb, then g (GPT), n (new), w (write). For an MBR, o instead of g.
sudo sgdisk --new=1:0:+500M --new=2:0:+600M --new=3:0:+256M --typecode=3:8200 /dev/vdb
sudo parted -s /dev/vdc mklabel msdos mkpart primary fat32 1MiB 201MiB mkpart primary btrfs 201MiB 100%
sudo udevadm settle

# mkfs.ext4 is mke2fs -t ext4.
sudo mkfs.ext4 -q -L photos /dev/vdb1
sudo mkfs.xfs -q -L films /dev/vdb2
sudo mkswap /dev/vdb3
sudo mkfs.vfat /dev/vdc1
sudo mkfs.btrfs -q /dev/vdc2

# Subvolumes are made in a mounted filesystem.
sudo mount /dev/vdc2 /mnt
sudo btrfs subvolume create /mnt/snapshots
sudo umount /mnt

lsblk -f /dev/vdb /dev/vdc
