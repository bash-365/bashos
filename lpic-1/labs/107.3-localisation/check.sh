ok 'the time zone is Europe/Lisbon' '[ "$(readlink -f /etc/localtime)" = "$(readlink -f /usr/share/zoneinfo/Europe/Lisbon)" ]'
ok 'the locale de_DE.UTF-8 exists' 'locale -a | grep -ix "de_DE.utf-\?8"'
ok 'a new login uses it' 'as_student locale | grep -E "^LANG=\"?de_DE.UTF-8\"?$"'
ok '~/menu.txt is right, in UTF-8' '[ "$(cat "$S/menu.txt")" = "$(printf "Crème brûlée 4 £\nJalapeño 2 £")" ]'
ok '~/tokyo.txt is right' '[ "$(cat "$S/tokyo.txt")" = "$(TZ=Asia/Tokyo LC_ALL=C date -d @1700000000)" ]'
finish
