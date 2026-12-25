p=$S/project
ok 'the old logs are gone' '[ -z "$(find $p -name "*.log" -mtime +30)" ] && [ ! -e "$p/src/build run.log" ]'
ok 'the newer logs and the other old files are still there' '[ -e $p/new.log ] && [ -e $p/src/today.log ] && [ -e $p/src/main.c ] && [ -e $p/catalog ]'
ok '~/big.txt lists the two large files' '[ "$(sed "s|.*/||" "$S/big.txt" | sort)" = "$(printf "data set.bin\nscan.pdf")" ]'
ok 'the copy is complete' 'diff -r $p $S/backup/project'
ok 'the copy kept times and permissions' '[ "$(stat -c "%a %Y" $S/backup/project/docs/manual.md)" = "$(stat -c "%a %Y" $p/docs/manual.md)" ]'
ok '~/docs.tar.xz is compressed with xz' 'xz -t "$S/docs.tar.xz"'
ok 'it holds docs/ and everything in it' 'tar -tf "$S/docs.tar.xz" | grep -x "docs/old notes/1999.txt" && ! tar -tf "$S/docs.tar.xz" | grep -v "^docs/"'
ok 'the cpio archive is unpacked' '[ "$(cat "$S/incoming/inbox/one.txt" "$S/incoming/two.txt")" = "$(printf "one\ntwo")" ]'
ok '~/disk.img is 5 MiB of zeros' 'cmp "$S/disk.img" <(head -c 5242880 /dev/zero)'
finish
