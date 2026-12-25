! id leo >/dev/null 2>&1 || userdel -r leo 2>/dev/null
useradd -m -s /bin/bash leo
echo leo:lpic1 | chpasswd
grep -ls leo /etc/sudoers.d/* | xargs -r rm -f
grep -ls leo /etc/security/limits.d/* | xargs -r rm -f
original /etc/sudoers /etc/security/limits.conf
install -D -m 4755 /usr/bin/id /opt/legacy/bin/oldtool
pkill -x oldserver || true
install -m 755 "$(readlink -f /usr/bin/nc)" /usr/local/bin/oldserver
systemd-run -q --collect --uid=games /usr/local/bin/oldserver -lk 127.0.0.1 $((8000 + RANDOM % 1000))
sleep 0.3
blank_answers open_port port_user
