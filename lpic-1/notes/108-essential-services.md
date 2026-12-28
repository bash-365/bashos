# Topic 108: Essential System Services

> Exam 102, 12 questions: the clock, the logs, mail, and printing.

This topic elsewhere: the quest [The Daemons' Watch](https://it-journey.dev/quests/0110/paladins-oath-08-the-daemons-watch/), the business guide [Accounts, schedules and logs as controls](https://www.bash-365.com/tools/business/accounts-schedules-and-logs/), and the satire [The commands that left your server](https://lifehacker.dev/hacks/linux-exam-commands-that-left-your-server/).

## 108.1 Maintain system time

Weight 3 · [lab](../labs/108.1-time/task.md)

There are two clocks. The **system clock** is in the kernel, and counts in UTC. The **hardware clock** (RTC) runs on a battery while the machine is off, and should be in UTC too.

```bash
date                               # show; date +%F, date -u, date -d '2 days ago'
date -s '2026-05-01 12:00'         # set the system clock; also date 050112002026 (MMDDhhmmYYYY)
hwclock -r                         # read the hardware clock
hwclock -w                         # system to hardware (--systohc)
hwclock -s                         # hardware to system (--hctosys)
timedatectl                        # both clocks, the time zone, and whether NTP is on
timedatectl set-ntp true
timedatectl set-local-rtc 0        # hardware clock in UTC
```

The time zone is the file `/etc/localtime`, a link into `/usr/share/zoneinfo/`, and on Debian also `/etc/timezone`: see 107.3.

**NTP** (UDP port 123) keeps clocks right. Servers have a **stratum**: 0 is an atomic clock or GPS, 1 a server connected to it, and so on. `pool.ntp.org` hands out public servers near you.

| | Classic NTP | chrony |
| --- | --- | --- |
| Daemon | `ntpd` | `chronyd` |
| Configuration | `/etc/ntp.conf` | `/etc/chrony.conf`, on Debian `/etc/chrony/chrony.conf` |
| Look at the sources | `ntpq -p` | `chronyc sources`, `chronyc tracking` |
| Set the clock once | `ntpdate pool.ntp.org`, `ntpd -gq` | `chronyc makestep` |

Both files have `server` and `pool` lines, and `allow` is chrony's. Restart the daemon after a change:

```
# a name that stands for several servers, and one server
pool pool.ntp.org iburst
server time.example.org iburst
# clients that may ask this machine
allow 192.168.7.0/24
```

In the output of ntpq -p, `*` marks the server in use, `offset` is the difference in milliseconds, and `reach` 377 means that the last eight requests were all answered. ntpd refuses to work if the clock is off by more than 1000 seconds, unless it starts with `-g`.

systemd has its own small client, `systemd-timesyncd`.

## 108.2 System logging

Weight 4 · [lab](../labs/108.2-logging/task.md)

**syslog.** A message has a facility and a priority.

- Facilities: `auth`, `authpriv`, `cron`, `daemon`, `kern`, `lpr`, `mail`, `news`, `syslog`, `user`, `uucp`, `local0` to `local7`.
- Priorities, from the worst: `emerg` (0), `alert`, `crit`, `err`, `warning`, `notice`, `info`, `debug` (7).

`/etc/rsyslog.conf`, and files in `/etc/rsyslog.d/`, have rules of a selector and an action:

```
mail.err                      /var/log/mail.err       # err and everything worse
cron.=info                    /var/log/cron.info      # exactly info
*.info;mail.none;authpriv.none  /var/log/messages     # all info and worse, without two facilities
kern.*                        @192.0.2.10             # to another machine by UDP; @@ is TCP
*.emerg                       :omusrmsg:*             # to every user who is logged in
```

Usual files in `/var/log/`: `syslog` or `messages`, `auth.log` or `secure`, `mail.log` or `maillog`, `kern.log`. `last` and `lastb` read the binary files `wtmp` and `btmp`. The older `syslog` daemon and `syslog-ng` have the same task as rsyslog.

`logger -t backup -p user.warning 'Disk almost full'` writes a message from a script.

**logrotate** renames, compresses and deletes old logs. Cron or a timer starts it once a day. The defaults are in `/etc/logrotate.conf`, and packages add files to `/etc/logrotate.d/`:

```
/var/log/lab.log {
    weekly          # daily, monthly, or size 10M
    rotate 4        # keep four old files
    compress        # delaycompress leaves the newest one alone
    missingok
    notifempty
    create 640 root adm
    postrotate
        systemctl reload rsyslog
    endscript
}
```

`logrotate -d FILE` shows what would happen, and `-f` does it now.

**The systemd journal**

| Command | Shows |
| --- | --- |
| `journalctl -f`, `-n 50`, `-r`, `-e` | New messages as they come; the last 50; newest first; jump to the end |
| `journalctl -u ssh` | One unit |
| `journalctl -p err` | err and worse; `-p warning..err` a range |
| `journalctl --since '2 hours ago' --until 12:00` | By time |
| `journalctl -b -1`, `-k`, `--list-boots` | The boot before; the kernel; all boots |
| `journalctl _UID=1000`, `/usr/sbin/sshd` | By field, by program |
| `journalctl -o json-pretty` | Every field |
| `journalctl --disk-usage` | The space it takes |
| `journalctl --vacuum-size=200M`, `--vacuum-time=30d` | Deletes old data |
| `journalctl -D /mnt/var/log/journal` | The journal of another system, for example from a rescue system. `--file` one file |

`/etc/systemd/journald.conf` sets `Storage=`: `volatile` keeps the journal in `/run/log/journal`, `persistent` in `/var/log/journal/`, `auto` in the second if that directory exists, and `none` drops it. `SystemMaxUse=` limits the size, `MaxRetentionSec=` the age, and `ForwardToSyslog=` hands messages to a syslog daemon. rsyslog can also read the journal itself, with its module imjournal.

`systemd-cat -t backup -p info /usr/local/bin/backup` runs a program, and sends its output to the journal.

## 108.3 Mail Transfer Agent (MTA) basics

Weight 3 · [lab](../labs/108.3-mail/task.md)

An **MTA** moves mail between machines by SMTP (port 25), an MDA puts it into a mailbox, and an MUA such as `mail` is what people use.

| MTA | Remember |
| --- | --- |
| Sendmail | The oldest. Complicated configuration in `/etc/mail/` |
| Postfix | Several small programs, `/etc/postfix/main.cf`, the command `postconf` |
| Exim | One program, was the default on Debian |

All of them have the commands of sendmail, so that programs do not need to know which one is installed:

| Command | What it does |
| --- | --- |
| `sendmail user@host` | Sends what comes on standard input |
| `mailq`, `sendmail -bp` | Shows the queue |
| `newaliases`, `sendmail -bi` | Compiles `/etc/aliases` |
| `sendmail -q` | Tries to deliver the queue now |

**Redirecting**

- `/etc/aliases`, for the whole system, needs `newaliases` after each change:
  ```
  postmaster: root
  root: lena, tom@example.org
  webteam: :include:/etc/mail/webteam
  ```
  From a script: `echo 'office: lena' | sudo tee -a /etc/aliases && sudo newaliases`.
- `~/.forward`, for one user, holds addresses. `\lena` in lena's own file keeps a copy in her mailbox. It must not be writable for others.

`echo text | mail -s subject user` sends, and `mail` alone reads. Mailboxes are `/var/mail/USER` or `/var/spool/mail/USER`. In Postfix, `postqueue -f` delivers the queue now, and `postsuper -d ID` deletes a message. The log is `/var/log/mail.log` or `maillog`.

## 108.4 Manage printers and printing

Weight 2 · [lab](../labs/108.4-printing/task.md)

**CUPS** speaks IPP on port 631. `http://localhost:631` is its web interface. In `/etc/cups/`:

| File | Content |
| --- | --- |
| `cupsd.conf` | The server: `Listen`, `Browsing`, who may connect |
| `printers.conf` | The queues. Do not edit it while CUPS is running |
| `ppd/` | What each printer can do |
| `client.conf` | The server that this machine prints to |

The log is `/var/log/cups/error_log`, and jobs wait in `/var/spool/cups/`.

| Task | BSD (lpd legacy interface) | System V |
| --- | --- | --- |
| Print | `lpr -P office file`, `-#3` for three copies | `lp -d office file`, `-n 3` |
| Show the queue | `lpq -P office`, `-a` all | `lpstat -o office`, `lpstat -t` everything |
| Remove a job | `lprm -P office 12`, `lprm -` all of your own | `cancel office-12`, `cancel -a office` |

```bash
lpadmin -p office -E -v ipp://printer.local/ipp -m everywhere    # create; -x deletes
lpadmin -d office                   # default for the system; lpoptions -d for yourself
cupsdisable office; cupsenable office     # stop and start printing; jobs go on waiting
cupsreject office; cupsaccept office      # refuse and accept new jobs
lpinfo -v                           # devices that CUPS can see
```

If nothing comes out: is the queue enabled, and does it accept jobs (`lpstat -t`)? Is there an error in the log? Can this machine reach the printer?
