# Selector and action. local3.* means every priority; local3.err would mean err and worse.
echo 'local3.* /var/log/lab.log' | sudo tee /etc/rsyslog.d/lab.conf
sudo systemctl restart rsyslog

sudo tee /etc/logrotate.d/lab <<'END'
/var/log/lab.log {
    weekly
    rotate 4
    compress
    missingok
}
END
# -d shows what would happen, and changes nothing.
sudo logrotate -d /etc/logrotate.d/lab

sudo mkdir -p /etc/systemd/journald.conf.d
sudo tee /etc/systemd/journald.conf.d/lab.conf <<'END'
[Journal]
Storage=persistent
SystemMaxUse=200M
END
sudo systemctl restart systemd-journald

logger -t exam -p user.warning 'The exam is near'

sudo journalctl -u cron.service --no-pager >~/cron.txt
