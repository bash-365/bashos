rm -rf "${S:?}/unpacked" "${S:?}/rpms" /etc/yum.repos.d/lab.repo
rpm -q tree >/dev/null && dnf -q -y remove tree
rpm -q zip >/dev/null && dnf -q -y remove zip
runuser -u student -- mkdir "$S/rpms"
dnf -q download --destdir "$S/rpms" zip
chown student: "$S/rpms"/*
chmod 0700 /usr/bin/lsof
blank_answers ps_package sshd_unit
