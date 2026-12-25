# sgdisk does in one line what gdisk and fdisk ask step by step. ef00 is EFI System, 8e00 Linux LVM.
sudo sgdisk --new=1:0:+200M --typecode=1:ef00 --new=2:0:0 --typecode=2:8e00 /dev/vdb

# Physical volume, volume group, logical volume.
sudo pvcreate /dev/vdb2
sudo vgcreate data /dev/vdb2
sudo lvcreate --yes --name web --size 400M data

sudo mkfs.ext4 -q /dev/data/web
sudo mkdir -p /srv/web
sudo mount /dev/data/web /srv/web

# -r grows the filesystem along with the volume. Without it, run resize2fs afterwards.
sudo lvextend -r --size 800M /dev/data/web

sudo lvcreate --yes --name swap --size 256M data
sudo mkswap /dev/data/swap
sudo swapon /dev/data/swap

lsblk /dev/vdb
# On Debian, /sbin is only in root's PATH, so ask with sudo.
sudo swapon --show
