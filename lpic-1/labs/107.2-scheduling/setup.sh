systemctl disable -q --now heartbeat.timer 2>/dev/null || true
rm -f /etc/systemd/system/heartbeat.{timer,service} /etc/cron.d/cleanup /etc/cron.allow /etc/cron.deny
systemctl daemon-reload
id guest1 >/dev/null 2>&1 || useradd -m guest1
crontab -u student -r 2>/dev/null || true
atq | cut -f 1 | xargs -r atrm
for name in report cleanup heartbeat; do
  printf '#!/bin/sh\nlogger -t %s "%s ran"\n' "$name" "$name" >"/usr/local/bin/$name"
  chmod 755 "/usr/local/bin/$name"
done
