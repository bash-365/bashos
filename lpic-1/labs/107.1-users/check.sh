field() { getent passwd "$1" | cut -d : -f "$2"; }
shadow() { getent shadow "$1" | cut -d : -f "$2"; }
ok 'the group ops has the GID 3000' '[ "$(getent group ops | cut -d : -f 3)" = 3000 ]'
ok 'maria has the UID 3001' '[ "$(id -u maria)" = 3001 ]'
ok 'her full name is Maria Silva' '[ "$(field maria 5 | cut -d , -f 1)" = "Maria Silva" ]'
ok 'she has Bash and a home directory' '[ "$(field maria 7)" = /bin/bash ] && [ "$(stat -c %U "$(field maria 6)")" = maria ]'
ok 'ops is an additional group of hers' 'id -nG maria | grep -w ops && [ "$(id -gn maria)" != ops ]'
ok 'her password lasts 60 days, with 10 days of warning' '[ "$(shadow maria 5)" = 60 ] && [ "$(shadow maria 6)" = 10 ]'
ok 'backupbot is a system account' '[ "$(id -u backupbot)" -lt 1000 ]'
ok 'nobody can log in to it' '[ "$(field backupbot 7)" = /usr/sbin/nologin ]'
ok 'the password of leo is locked, not removed' '[[ "$(shadow leo 2)" == "!"*\$* ]]'
ok 'temp expires on 31 January 2030' '[ "$(shadow temp 8)" = "$(($(date -ud 2030-01-31 +%s) / 86400))" ]'
ok 'oldteam is now newteam, with its members' '! getent group oldteam && getent group newteam | grep -w leo | grep -w temp'
ok 'gone is gone, with the home directory' '! id gone && [ ! -e /home/gone ]'
finish
