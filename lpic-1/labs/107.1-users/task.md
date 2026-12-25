---
machines: debian
---
# Manage users and groups

Objective 107.1

1. Create the group `ops` with the GID 3000.
2. Create the user `maria`: UID 3001, full name `Maria Silva`, login shell `/bin/bash`, with a home directory, and `ops` as an additional group.
3. `maria` has to change her password at least every 60 days, and is warned 10 days before.
4. Create the system account `backupbot`, which nobody can log in to: its shell is `/usr/sbin/nologin`.
5. Lock the password of `leo`, but keep the account.
6. The account `temp` must expire on 31 January 2030.
7. Rename the group `oldteam` to `newteam`. Its members must stay in it.
8. Delete the user `gone`, together with the home directory.

Useful: `useradd`, `usermod`, `userdel`, `groupadd`, `groupmod`, `chage`, `passwd`, `getent`
