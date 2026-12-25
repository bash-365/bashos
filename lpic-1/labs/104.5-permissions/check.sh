d=/srv/team
rm -f $d/by-anna
ok 'anna can create a file in /srv/team' 'runuser -u anna -- touch $d/by-anna'
ok 'it belongs to the group dev' '[ "$(stat -c %G $d/by-anna)" = dev ]'
ok 'ben cannot delete it' 'ls $d/by-anna && runuser -u ben -- ls $d && ! runuser -u ben -- rm -f $d/by-anna'
ok 'other users cannot look inside' '[ -d $d ] && ! runuser -u nobody -- ls $d'
ok 'plan.txt belongs to anna and dev' '[ "$(stat -c "%U %G" /srv/plan.txt)" = "anna dev" ]'
ok 'plan.txt has the right mode' '[ "$(stat -c %a /srv/plan.txt)" = 640 ]'
ok 'show-id has the SUID bit' '[ "$(stat -c %a /usr/local/bin/show-id)" = 4755 ]'
ok 'new files of student get 640' '[ "$(as_student "f=\$(mktemp -u); touch \$f; stat -c %a \$f; rm \$f")" = 640 ]'
ok 'new directories of student get 750' '[ "$(as_student "d=\$(mktemp -u); mkdir \$d; stat -c %a \$d; rmdir \$d")" = 750 ]'
rm -f $d/by-anna
finish
