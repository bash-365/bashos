---
machines: debian
---
# Set the time zone, the language and the encoding

Objective 107.3

1. Set the time zone of the system to `Europe/Lisbon`.
2. Make the locale `de_DE.UTF-8` available, and make it the default of the system for new logins.
3. `~/menu-latin1.txt` is encoded in ISO-8859-1. Save it as UTF-8 in `~/menu.txt`.
4. Save in `~/tokyo.txt` the output of `date -d @1700000000`, as a user in the time zone `Asia/Tokyo` with the locale `C` would see it. Do not change the settings of the system for this.

Useful: `timedatectl`, `/etc/localtime`, `/usr/share/zoneinfo`, `/etc/locale.gen`, `locale-gen`, `update-locale` or `localectl`, `iconv`, `TZ`, `LC_ALL`
