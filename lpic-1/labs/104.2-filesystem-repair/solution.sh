# -n: show what would be done, and where the backup superblocks are, but write nothing.
# The first backup is at 32768 with 4 KiB blocks, and at 8193 with 1 KiB blocks.
sudo mke2fs -n -b 4096 /dev/vdb

# -y answers yes to every question. Exit status 1 means: errors were found and corrected.
sudo e2fsck -y -b 32768 /dev/vdb || [ $? -eq 1 ]

sudo mount /dev/vdb /mnt
cp /mnt/survivor.txt ~/
sudo umount /mnt

sudo tune2fs -L archive -c 30 -m 1 /dev/vdc

# du counts blocks in use, df -i shows inodes.
sudo du -xh --max-depth=1 /usr | sort -h
df -i /
cat >~/answers <<END
largest = $(sudo du -x --max-depth=1 /usr | sort -n | tail -n 2 | head -n 1 | cut -f 2)
inodes = $(df --output=itotal / | tail -n 1)
END
