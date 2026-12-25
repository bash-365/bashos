is() { [ "$(lsblk -dnbo "$2" "$1" | tr -d ' ')" = "$3" ]; }
ok '/dev/vdb has a GPT' 'is /dev/vdb PTTYPE gpt'
ok 'vdb1: 500 MiB, ext4, label photos' 'is /dev/vdb1 SIZE $((500 << 20)) && is /dev/vdb1 FSTYPE ext4 && is /dev/vdb1 LABEL photos'
ok 'vdb2: 600 MiB, XFS, label films' 'is /dev/vdb2 SIZE $((600 << 20)) && is /dev/vdb2 FSTYPE xfs && is /dev/vdb2 LABEL films'
ok 'vdb3: 256 MiB, swap' 'is /dev/vdb3 SIZE $((256 << 20)) && is /dev/vdb3 FSTYPE swap'
ok '/dev/vdc has an MBR' 'is /dev/vdc PTTYPE dos'
ok 'vdc1: 200 MiB, VFAT' 'is /dev/vdc1 SIZE $((200 << 20)) && is /dev/vdc1 FSTYPE vfat'
ok 'vdc2: Btrfs' 'is /dev/vdc2 FSTYPE btrfs'
ok 'the subvolume snapshots exists' \
  'dir=$(mktemp -d) && mount -o subvolid=5 /dev/vdc2 $dir && btrfs subvolume show $dir/snapshots; result=$?; umount $dir; rmdir $dir; exit $result'
finish
