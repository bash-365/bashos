# Topic 107: Administrative Tasks

> Exam 102, 12 questions: users and groups, scheduled jobs, and the language and time zone of a system.

## 107.1 Manage user and group accounts and related system files

Weight 5, the highest of all · [Lab 107.1: users](../labs/107.1-users/task.md) · start with `./lab start 107.1`

**The files**

```
/etc/passwd   lena:x:1001:1001:Lena Berg,,,:/home/lena:/bin/bash
              name:password:UID:primary GID:comment (GECOS):home directory:shell

/etc/shadow   lena:$y$j9T$...:20000:0:90:7:14:21000:
              name:hash:last change:minimum:maximum:warning:inactive:expires:reserved

/etc/group    ops:x:3000:lena,tom
              name:password:GID:additional members
```

- `x` in passwd means that the hash is in `/etc/shadow`. Everybody can read passwd, only root can read shadow.
- Days in shadow count from 1 January 1970. `!` or `*` in front of the hash, or in place of it, locks the password. An empty field means that no password is needed.
- UID 0 is root, whatever the name. 1 to 999 are system accounts, and people start at 1000. The limits are in `/etc/login.defs`.

**The commands**

| Command | Options |
| --- | --- |
| `useradd` | `-m` create the home directory, from `/etc/skel/`; `-d` its path; `-u` UID; `-g` primary group; `-G` additional groups; `-s` shell; `-c` comment; `-e` expiry date; `-r` system account; `-D` show the defaults |
| `usermod` | The same, and: `-aG` add to groups, `-l` new name, `-L` and `-U` lock and unlock, `-d /new -m` move the home directory |
| `userdel` | `-r` with home directory and mail |
| `groupadd`, `groupmod`, `groupdel` | `-g` GID, `groupmod -n new old` rename. A primary group of a user cannot be deleted |
| `passwd` | Set a password. `-l` lock, `-u` unlock, `-e` expire now, `-d` remove, `-S` status |
| `chage` | `-l` list, `-m` minimum days, `-M` maximum, `-W` warning, `-I` inactive, `-E` account expires, `-d 0` change at the next login |
| `getent passwd lena` | The entry from any source: files, LDAP |
| `id`, `groups` | UID, GID and groups of a user |

**Easy to mix up:** `usermod -G` without `-a` replaces all additional groups. `passwd -l` locks the password, but a login with an SSH key still works; `usermod -e 1` (or `chage -E 0`) closes the account.

Accounts for services have the shell `/usr/sbin/nologin` or `/bin/false`. New groups count only after the next login.

**A worked account.** Create a group, a person whose files come from `/etc/skel`, and a second group she only belongs to:

```bash
sudo groupadd -g 4000 staff
sudo useradd -m -u 4001 -g staff -s /bin/bash -c 'Nina Costa' nina
sudo passwd nina
id nina
# uid=4001(nina) gid=4000(staff) groups=4000(staff)
ls -A /home/nina
# .bash_logout  .bashrc  .profile     (copied from /etc/skel)
```

`-m` creates the home directory and copies `/etc/skel`. `-g staff` makes `staff` the **primary** group: new files of `nina` belong to it. A **supplementary** group is extra membership:

```bash
sudo groupadd -g 4002 web
sudo usermod -aG web nina          # -a adds; without -a, -G replaces every supplementary group
id nina
# uid=4001(nina) gid=4000(staff) groups=4000(staff),4002(web)
```

`chage` reads and sets the password dates in `/etc/shadow`:

```bash
sudo chage -M 90 -W 14 nina        # change at least every 90 days, warn 14 days before
sudo chage -l nina
# Last password change                    : Dec 28, 2026
# Password expires                        : Mar 28, 2027
# Password inactive                       : never
# Account expires                         : never
# Minimum number of days between password change : 0
# Maximum number of days between password change : 90
# Number of days of warning before password expires : 14
```

Lock the password, or expire the whole account:

```bash
sudo usermod -L nina               # or passwd -l nina: a ! in front of the hash
sudo passwd -S nina
# nina L ...
sudo usermod -U nina               # unlock
sudo chage -E 2030-01-31 nina      # the account itself ends on this day
sudo usermod -e 1 nina             # expire now: login is refused even with an SSH key
```

## 107.2 Automate system administration tasks by scheduling jobs

Weight 4 · [Lab 107.2: scheduling](../labs/107.2-scheduling/task.md) · start with `./lab start 107.2`

**cron**

```
# minute  hour  day of month  month  day of week    command
  30      6     *             *      1-5            /usr/local/bin/report
  */15    *     *             *      *              /usr/local/bin/poll
  0       2     1,15          *      *              /usr/local/bin/backup
```

- In the day of the week, 0 and 7 are Sunday. If both day fields are set, **either** one is enough.
- `@daily`, `@hourly`, `@weekly`, `@monthly` and `@reboot` stand for the five fields.
- `crontab -e` edits, `-l` lists, `-r` removes your table; `-u lena` works on somebody else's, as root. The files are below `/var/spool/cron/`.
- `/etc/crontab` and the files in `/etc/cron.d/` have a sixth field before the command: the **user**.
- Scripts in `/etc/cron.hourly/`, `/etc/cron.daily/`, `/etc/cron.weekly/` and `/etc/cron.monthly/` run once in that period. `anacron` makes up for runs that were missed while the machine was off.
- cron has a short PATH, and mails the output to the user, or to `MAILTO`.

**at** runs a job once:

```bash
echo '/usr/local/bin/report' | at 22:00      # also: noon tomorrow, now + 2 hours, 5pm Friday
atq            # list; the same as at -l
atrm 3         # delete; the same as at -d 3
batch          # run when the load is low
```

**Who may?** If `/etc/cron.allow` exists, only the users in it. If not, everybody except those in `/etc/cron.deny`. For at, the files are `/etc/at.allow` and `/etc/at.deny`. If neither file exists, it depends on the system: often only root.

**systemd timers** start a service of the same name:

```ini
[Timer]
OnCalendar=Mon..Fri 06:30
# or relative: OnBootSec=10min, OnUnitActiveSec=1h
Persistent=true

[Install]
WantedBy=timers.target
```

Enable the timer, not the service: `systemctl enable --now report.timer`. `systemctl list-timers` shows when they run, and `systemd-analyze calendar 'Mon..Fri 06:30'` explains a time. For a single job without files: `systemd-run --on-active=2h /usr/local/bin/report`.

## 107.3 Localisation and internationalisation

Weight 3 · [Lab 107.3: localisation](../labs/107.3-localisation/task.md) · start with `./lab start 107.3`

**Time zone.** `/etc/localtime` is a link to a file below `/usr/share/zoneinfo/`. Debian also has the name in `/etc/timezone`.

```bash
timedatectl set-timezone Europe/Lisbon       # timedatectl list-timezones
tzselect                                     # asks, and prints the name; it changes nothing
TZ=Asia/Tokyo date                           # another zone for one command
```

Linux counts seconds since 1 January 1970 UTC. The zone only changes how `date` and others show them.

**Language.** A locale is `language_COUNTRY.encoding`, such as `pt_BR.UTF-8`. `/usr/bin/locale` shows the settings, and `locale -a` the locales that are installed.

| Variable | Sets |
| --- | --- |
| `LANG` | The default for everything |
| `LC_*` | One area: `LC_TIME`, `LC_NUMERIC`, `LC_MONETARY`, `LC_COLLATE` (sorting), `LC_CTYPE` (characters), `LC_MESSAGES`, `LC_PAPER` |
| `LC_ALL` | Overrides all others |

`LC_ALL=C` in a script gives output in English and sorting by bytes. The default of the system is in `/etc/locale.conf`, or `/etc/default/locale`: use `localectl set-locale LANG=...`. Debian generates the locales in `/etc/locale.gen` with `locale-gen`: first remove the `#` before a line such as `pt_BR.UTF-8 UTF-8`.

**Encodings**

| Name | What it is |
| --- | --- |
| ASCII | 7 bits, 128 characters, English only |
| ISO-8859 | A family with 8 bits: ISO-8859-1 (Latin-1) for Western Europe, ISO-8859-15 with the euro sign |
| Unicode | A number for every character of all writing systems |
| UTF-8 | Writes Unicode in 1 to 4 bytes. ASCII text is also UTF-8 |

`iconv -f ISO-8859-1 -t UTF-8 old.txt > new.txt` converts, and `iconv -l` lists what it knows.
