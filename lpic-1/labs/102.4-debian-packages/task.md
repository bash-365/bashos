---
machines: debian
internet: yes
---
# Manage packages on Debian

Objective 102.4

1. Install the package `tree`.
2. In `~/answers`, fill in:
   - `pgrep_package`: the package that installed `/usr/bin/pgrep`
   - `cron_config`: the full path of the configuration file in `/etc/default` that belongs to the package `cron`
3. The package `colordiff` was removed, but its configuration is still here. Get rid of that too.
4. A file of the package `bc` was changed after it was installed. Find it, and put the original back.
5. Keep `nano` at its present version when the rest of the system is upgraded.

Useful: `apt-get`, `apt-mark`, `dpkg -S`, `-L`, `-l`, `-P`, `-V`
