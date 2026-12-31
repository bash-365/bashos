job=$(atq | head -n 1 | cut -f 1)
prop() { systemctl show -P "$2" "$1"; }
ok 'the crontab of student is right' \
  'crontab -u student -l | tr -s " \t" " " | grep -xiE " ?30 0?6 \* \* (1-5|1,2,3,4,5|mon-fri|mon,tue,wed,thu,fri) /usr/local/bin/report.*"'
ok '/etc/cron.d/cleanup is right' \
  'tr -s " \t" " " </etc/cron.d/cleanup | grep -xE " ?15 0?2 0?1 \* \* root /usr/local/bin/cleanup.*"'
ok 'one at job is waiting, for student' '[ "$(atq | wc -l)" = 1 ] && [ "$(atq | awk "{ print \$NF }")" = student ]'
ok 'it runs at noon tomorrow' '[ "$(date -d "$(atq | awk "NR==1 { print \$2, \$3, \$4, \$5, \$6 }")" "+%F %H:%M")" = "$(date -d tomorrow +%F) 12:00" ]'
ok 'it creates the file' 'at -c "$job" | grep -E "^touch (/home/student|~)/at-was-here"'
ok 'student may use cron' 'runuser -u student -- crontab -l'
ok 'guest1 may not' 'runuser -u guest1 -- crontab -l 2>&1 | grep -i "not allowed"'
ok 'heartbeat.timer runs daily at 03:00' 'prop heartbeat.timer TimersCalendar | grep "OnCalendar=\*-\*-\* 03:00:00"'
ok 'it makes up for a missed run' '[ "$(prop heartbeat.timer Persistent)" = yes ]'
ok 'it is active now and at boot' 'systemctl is-active heartbeat.timer && systemctl is-enabled heartbeat.timer'
ok 'heartbeat.service runs the program' 'prop heartbeat.service ExecStart | grep "path=/usr/local/bin/heartbeat" && systemctl start heartbeat.service && journalctl -t heartbeat --since -1min | grep "heartbeat ran"'
finish
