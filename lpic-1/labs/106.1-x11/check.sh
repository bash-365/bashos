f=/etc/X11/xorg.conf.d/00-keyboard.conf
section() { sed 's/#.*//' $f | tr -s '[:space:]' ' '; }
ok 'the file has one complete InputClass section' '[ "$(grep -ciE "^[[:space:]]*Section[[:space:]]+\"InputClass\"" $f)" = 1 ] && [ "$(grep -ciE "^[[:space:]]*EndSection" $f)" = 1 ]'
ok 'the section has an identifier' 'section | grep -iE "Identifier \"[^\"]+\""'
ok 'it matches every keyboard' 'section | grep -iE "MatchIsKeyboard \"(on|true|yes|1)\""'
ok 'it sets the layout de' 'section | grep -iE "Option \"XkbLayout\" \"de\""'
ok 'display is right' '[ "$(answer display)" = "rocky:0.1" ]'
ok 'allow_host is right' '[[ "$(answer allow_host)" =~ ^xhost\ +\+\ ?(inet:)?rocky$ ]]'
ok 'error_file is right' '[[ "$(answer error_file)" =~ ^(~|/home/student)/\.xsession-errors$ ]]'
finish
