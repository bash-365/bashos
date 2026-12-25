original /etc/aliases
newaliases
id leo >/dev/null 2>&1 || useradd -m -s /bin/bash leo
rm -f /home/leo/.forward /var/mail/leo /var/mail/student
postsuper -d ALL 2>/dev/null
# Mail for other machines has nowhere to go, so it waits in the queue.
postconf -e 'default_transport = retry:4.4.1 no route to that network'
postfix reload 2>/dev/null
echo 'Is anybody there?' | runuser -u leo -- mail -s 'Hello' support@unreachable.lpic1.test
for _ in 1 2 3 4 5 6 7 8 9 10; do mailq | grep -q unreachable && break; sleep 0.3; done
blank_answers stuck_recipient
