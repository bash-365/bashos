# Minute, hour, day of the month, month, day of the week. `crontab -e` opens an editor instead.
echo '30 6 * * 1-5 /usr/local/bin/report' | crontab -

# Files in /etc/cron.d and /etc/crontab have one more field: the user.
echo '15 2 1 * * root /usr/local/bin/cleanup' | sudo tee /etc/cron.d/cleanup

echo 'touch /home/student/at-was-here' | at noon tomorrow
atq

# If cron.allow exists, only the users in it may use crontab, and cron.deny is ignored.
echo student | sudo tee /etc/cron.allow

sudo tee /etc/systemd/system/heartbeat.service <<'END'
[Unit]
Description=Heartbeat

[Service]
Type=oneshot
ExecStart=/usr/local/bin/heartbeat
END
sudo tee /etc/systemd/system/heartbeat.timer <<'END'
[Unit]
Description=Daily heartbeat

[Timer]
OnCalendar=*-*-* 03:00:00
Persistent=true

[Install]
WantedBy=timers.target
END
sudo systemctl daemon-reload
# Enable the timer, not the service.
sudo systemctl enable --now heartbeat.timer
systemctl list-timers heartbeat.timer
