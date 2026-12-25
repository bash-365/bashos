# PRUNEPATHS lists directories that updatedb skips. PRUNENAMES skips names anywhere.
sudo sed -i 's|^PRUNEPATHS="|&/srv/library/private |' /etc/updatedb.conf
sudo updatedb
locate library

# which searches the PATH. whereis also finds manual pages; section 5 is about files.
which chage
whereis passwd
cat >~/answers <<END
chage_program = $(which chage)
passwd_manual = $(man -w 5 passwd)
logs = /var/log
config = /etc
own_software = /usr/local
runtime = /run
vendor_software = /opt
END
