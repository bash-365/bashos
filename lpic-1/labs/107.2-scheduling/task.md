---
machines: debian
---
# Schedule jobs with cron, at and systemd

Objective 107.2

1. In `student`'s own crontab: run `/usr/local/bin/report` at 06:30 from Monday to Friday.
2. In a new file `/etc/cron.d/cleanup`: run `/usr/local/bin/cleanup` as `root` at 02:15 on the first day of every month.
3. With `at`: run the command `touch /home/student/at-was-here` at noon tomorrow, as `student`.
4. Of the normal users, only `student` may use cron. `guest1` must be refused.
5. Create a systemd timer `heartbeat.timer` that starts the service `heartbeat.service` every day at 03:00. The service runs `/usr/local/bin/heartbeat` once. If the machine was off at that time, the job must run after the next boot. The timer must be active now and after a reboot.

Useful: `crontab -e`, crontab(5), `at`, `atq`, `systemctl list-timers`, `systemd-analyze calendar`, systemd.timer(5)
