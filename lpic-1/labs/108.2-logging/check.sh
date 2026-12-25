mark="check $RANDOM$RANDOM"
logger -p local3.debug "$mark debug"
logger -p local3.err "$mark err"
logger -p local4.err "$mark other"
for _ in 1 2 3 4 5 6; do grep -qs "$mark err" /var/log/lab.log && break; sleep 0.5; done
journald() { systemd-analyze cat-config systemd/journald.conf | grep -E "^$1=" | tail -n 1 | cut -d = -f 2; }
rotate() { logrotate -d -f /etc/logrotate.conf 2>&1; }
stanza() { cat /etc/logrotate.conf /etc/logrotate.d/* | sed 's/#.*//' | awk '/lab\.log/ { on = 1 } on { print } on && /}/ { exit }'; }
ok 'local3 messages of every priority reach /var/log/lab.log' 'grep "$mark debug" /var/log/lab.log && grep "$mark err" /var/log/lab.log'
ok 'other messages do not' '[ -s /var/log/lab.log ] && ! grep "$mark other" /var/log/lab.log'
ok 'logrotate accepts its configuration' 'rotate | grep "considering log /var/log/lab.log" && ! rotate | grep "^error:"'
ok 'it rotates the log weekly and keeps 4' 'stanza | grep -w weekly && stanza | grep -E "rotate[[:space:]]+4\b"'
ok 'it compresses, and accepts a missing log' 'stanza | grep -wE "^[[:space:]]*compress" && stanza | grep -w missingok'
ok 'the journal is kept on disk' '[ "$(journald Storage)" = persistent ]'
ok 'it may use 200 MB' '[ "$(journald SystemMaxUse)" = 200M ]'
ok 'the message is in the journal' 'journalctl -t exam -p warning..warning --facility=user | grep "The exam is near"'
ok '~/cron.txt has the entries of cron' 'grep "cron.*Started\|Started cron" "$S/cron.txt" && ! grep -i postfix "$S/cron.txt"'
finish
