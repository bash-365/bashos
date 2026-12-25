tuned() { tune2fs -l /dev/vdc | sed -n "s/^$1: *//p"; }
umount /dev/vdb 2>/dev/null || true
ok 'the filesystem on /dev/vdb is clean' 'e2fsck -fn /dev/vdb'
ok 'survivor.txt is in your home directory' 'grep "survived a broken superblock" "$S/survivor.txt"'
ok '/dev/vdc has the label archive' '[ "$(tuned "Filesystem volume name")" = archive ]'
ok '/dev/vdc is checked every 30 mounts' '[ "$(tuned "Maximum mount count")" = 30 ]'
ok '/dev/vdc reserves 1 %' '[ $(( ($(tuned "Reserved block count") * 1000 / $(tuned "Block count") + 5) / 10 )) = 1 ]'
ok 'largest is right' '[ "$(answer largest)" = "$(du -x --max-depth=1 /usr | sort -n | tail -n 2 | head -n 1 | cut -f 2)" ]'
ok 'inodes is right' '[ "$(answer inodes)" = "$(df --output=itotal / | tail -n 1 | tr -d " ")" ]'
finish
