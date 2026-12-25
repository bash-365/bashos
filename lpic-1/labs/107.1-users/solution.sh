sudo groupadd -g 3000 ops

# -G names additional groups. -g would set the primary one.
sudo useradd -m -u 3001 -c 'Maria Silva' -s /bin/bash -G ops maria
sudo chage -M 60 -W 10 maria
sudo chage -l maria

# -r takes a UID from the range for system accounts, and creates no home directory.
sudo useradd -r -s /usr/sbin/nologin backupbot

# Locking puts a ! before the hash in /etc/shadow. usermod -L does the same, -U or passwd -u undoes it.
sudo passwd -l leo

sudo chage -E 2030-01-31 temp
sudo groupmod -n newteam oldteam
sudo userdel -r gone
