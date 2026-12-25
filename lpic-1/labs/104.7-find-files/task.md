---
machines: debian
---
# Find system files, and know where they belong

Objective 104.7

1. `locate` does not know the files in `/srv/library` yet. Change that. But it must never show what is in `/srv/library/private`, also not after the nightly update.
2. In `~/answers`, fill in the full path of:
   - `chage_program`: the program `chage`
   - `passwd_manual`: the manual page that describes the file `/etc/passwd`
3. Also in `~/answers`: in which directory, according to the FHS, does each of these belong?
   - `logs`: log files of services
   - `config`: configuration of this machine
   - `own_software`: software that the administrator compiled for this machine
   - `runtime`: process IDs and sockets, which are gone after a reboot
   - `vendor_software`: a large add-on package that keeps all its files together

Useful: `updatedb`, `/etc/updatedb.conf`, `locate`, `whereis`, `which`, hier(7)
