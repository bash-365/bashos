fresh_disks
rm -rf /srv/projects /srv/archive /media/stick
mkfs.ext4 -q -F /dev/vdb
mkfs.xfs -q -f -L archive /dev/vdc
mkfs.vfat -n STICK /dev/sda >/dev/null
udevadm trigger --settle /dev/vdb /dev/vdc /dev/sda
