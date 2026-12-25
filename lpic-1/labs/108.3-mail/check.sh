mark="check-$RANDOM$RANDOM"
echo test | mail -s "$mark-alias" webmaster
echo test | mail -s "$mark-forward" leo
for _ in 1 2 3 4 5 6 7 8; do
  grep -qs "$mark-alias" /var/mail/student && grep -qs "$mark-forward" /var/mail/student && break
  sleep 0.5
done
ok 'mail for webmaster reaches student' 'grep "$mark-alias" /var/mail/student'
ok 'webmaster is an alias, not a user' '! id webmaster && [[ "$(postalias -q webmaster /etc/aliases)" == *student* ]]'
ok 'mail for leo reaches student' 'grep "$mark-forward" /var/mail/student'
ok 'leo has a .forward file' 'grep student /home/leo/.forward && ! postalias -q leo /etc/aliases'
ok 'stuck_recipient is right' '[ "$(answer stuck_recipient)" = support@unreachable.lpic1.test ]'
ok 'the message is no longer in the queue' '! mailq | grep unreachable'
finish
