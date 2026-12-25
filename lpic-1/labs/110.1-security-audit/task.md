---
machines: vm
---
# Audit a system and limit its users

Objective 110.1

1. Outside `/usr`, one program has the SUID bit, and it should not. Find it, and remove only that bit.
2. The user `leo` must change the password at the next login, and may have at most 50 processes.
3. `leo` may restart cron, and nothing else, with `sudo /usr/bin/systemctl restart cron`, without a password. Put the rule into its own file.
4. In `~/answers`, fill in:
   - `open_port`: the TCP port, between 8000 and 8999, that is open on this machine
   - `port_user`: the user whose process has opened it

Useful: `find / -perm`, `chage`, `/etc/security/limits.conf`, `ulimit`, `visudo -f`, sudoers(5), `sudo -l -U`, `ss`, `lsof -i`, `fuser`, `nmap`
