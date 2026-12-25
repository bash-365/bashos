original /etc/rsyslog.conf /etc/logrotate.conf /etc/systemd/journald.conf
grep -ls local3 /etc/rsyslog.d/* | xargs -r rm -f
grep -ls lab.log /etc/logrotate.d/* | xargs -r rm -f
rm -rf /etc/systemd/journald.conf.d
rm -f /var/log/lab.log* "${S:?}/cron.txt"
systemctl restart rsyslog systemd-journald
journalctl -q --rotate
journalctl -q --vacuum-time=1s
systemctl restart cron
