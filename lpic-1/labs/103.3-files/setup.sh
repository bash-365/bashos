rm -rf "${S:?}/project" "${S:?}/backup" "${S:?}/incoming"
rm -f "${S:?}"/{incoming.cpio,docs.tar.xz,big.txt,disk.img}
mkdir -p "$S/project/docs/old notes" "$S/project/src"
cd "$S/project"
touch -d '90 days ago' old.log 'src/build run.log'
touch -d '2 days ago' new.log src/today.log
touch -d '90 days ago' src/main.c catalog
echo '# Manual' >docs/manual.md
echo 'Keep me' >'docs/old notes/1999.txt'
chmod 600 docs/manual.md
touch -d '2020-02-20 20:20' docs/manual.md
head -c 1500000 /dev/zero >docs/scan.pdf
head -c 3000000 /dev/zero >'src/data set.bin'
head -c 900000 /dev/zero >src/small.bin
mkdir -p "$KEEP/cpio/inbox"
echo one >"$KEEP/cpio/inbox/one.txt"
echo two >"$KEEP/cpio/two.txt"
(cd "$KEEP/cpio" && find . | cpio -o --quiet >"$S/incoming.cpio")
chown -R student: "$S/project" "$S/incoming.cpio"
