is() { [ "$(answer "$1" | sed 's|\(.\)/*$|\1|')" = "$2" ]; }
ok 'locate finds the library' 'locate atlas-of-linux.txt'
ok 'locate does not find the private files' '! locate secret-diary.txt'
ok 'it stays that way after an update' 'updatedb && locate atlas-of-linux.txt && ! locate secret-diary.txt'
ok 'chage_program is right' 'is chage_program /usr/bin/chage'
ok 'passwd_manual is right' 'is passwd_manual "$(man -w 5 passwd)"'
ok 'logs is right' 'is logs /var/log'
ok 'config is right' 'is config /etc'
ok 'own_software is right' 'is own_software /usr/local'
ok 'runtime is right' 'is runtime /run || is runtime /var/run'
ok 'vendor_software is right' 'is vendor_software /opt'
finish
