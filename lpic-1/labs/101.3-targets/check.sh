ok 'the default target is multi-user' '[ "$(systemctl get-default)" = multi-user.target ]'
ok 'Ctrl+Alt+Del does nothing' '[ "$(systemctl is-enabled ctrl-alt-del.target)" = masked ]'
ok 'a reboot is planned' 'grep -x MODE=reboot /run/systemd/shutdown/scheduled'
ok 'it is about two hours away' \
  'left=$(($(sed -n "s/^USEC=//p" /run/systemd/shutdown/scheduled) / 1000000 - $(date +%s))); [ $left -gt 3600 ] && [ $left -le 7200 ]'
ok 'users see the message' 'grep "WALL_MESSAGE=.*Kernel" /run/systemd/shutdown/scheduled'
ok 'runlevel_1 is right' '[[ "$(answer runlevel_1)" =~ ^rescue(\.target)?$ ]]'
finish
