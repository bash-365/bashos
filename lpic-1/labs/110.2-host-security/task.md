---
machines: debian
---
# Close what is open

Objective 110.2

1. A service on port 7777 is started by a systemd socket when somebody connects. Nobody needs it. Stop it now, and keep it from coming back after a reboot.
2. One account can be used without any password. Lock it.
3. Besides `root`, there is a second account with the UID 0. Delete it, but not the home directory of `root`.
4. With TCP wrappers, refuse everybody access to `sshd`, except clients in the network `10.0.0.0/255.0.0.0`.
5. In `~/answers`, fill in `nologin_file`: the file that, while it exists, keeps everybody but root from logging in.

Useful: `ss -tlnp`, `systemctl list-sockets`, `/etc/shadow`, `/etc/passwd`, hosts_access(5), `sudo tcpdmatch sshd 192.0.2.1`
