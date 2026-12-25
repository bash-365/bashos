entry() { awk -v dir="$1" '$1 !~ /^#/ && $2 == dir' /etc/fstab; }
ok '/srv/projects is /dev/vdb, by UUID' 'entry /srv/projects | grep -iE "^(UUID=|/dev/disk/by-uuid/)\"?$(blkid -s UUID -o value /dev/vdb)"'
ok 'it is mounted, without SUID' '[ "$(findmnt -no SOURCE /srv/projects)" = /dev/vdb ] && findmnt -no OPTIONS /srv/projects | grep -w nosuid'
ok '/srv/archive is /dev/vdc, by label' 'entry /srv/archive | grep -E "^(LABEL=|/dev/disk/by-label/)\"?archive"'
ok 'it is mounted read-only' '[ "$(findmnt -no SOURCE /srv/archive)" = /dev/vdc ] && findmnt -no OPTIONS /srv/archive | grep -E "^ro(,|$)"'
ok 'both are mounted at boot' 'entry /srv/projects && entry /srv/archive | grep . && ! grep -E "^[^#].*/srv/(projects|archive).*noauto" /etc/fstab'
ok 'the stick is not mounted at boot' 'entry /media/stick | grep -w noauto && ! findmnt /media/stick'
ok 'student can mount and unmount the stick' 'as_student "mount /media/stick && umount /media/stick"'
ok 'fstab has no errors' 'findmnt --verify'
finish
