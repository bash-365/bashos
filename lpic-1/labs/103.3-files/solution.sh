# Run it with -print first, and only then with -delete.
find ~/project -type f -name '*.log' -mtime +30 -print
find ~/project -type f -name '*.log' -mtime +30 -delete

# find rounds sizes up to the unit: +1M means "more than 1 whole MiB". With c it counts bytes.
find ~/project -type f -size +1048576c >~/big.txt

# -a is short for: recursive, and preserve everything.
mkdir -p ~/backup
cp -a ~/project ~/backup/

# -C changes the directory first, so the paths in the archive start at docs/.
tar -cJf ~/docs.tar.xz -C ~/project docs
tar -tf ~/docs.tar.xz

mkdir -p ~/incoming
cd ~/incoming
cpio -id <~/incoming.cpio

dd if=/dev/zero of=~/disk.img bs=1M count=5
