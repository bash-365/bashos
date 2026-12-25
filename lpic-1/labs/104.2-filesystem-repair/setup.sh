fresh_disks
rm -f "${S:?}/survivor.txt"
mkfs.ext4 -q -F -b 4096 /dev/vdb
mkfs.ext4 -q -F -b 4096 /dev/vdc
mount /dev/vdb /mnt
echo 'This file survived a broken superblock.' >/mnt/survivor.txt
umount /mnt
dd if=/dev/zero of=/dev/vdb bs=4096 count=1 conv=fsync status=none
udevadm trigger --settle /dev/vdb
blank_answers largest inodes
