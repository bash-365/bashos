# -4000 matches files with the SUID bit, 2000 would be SGID. -xdev stays on this filesystem.
sudo find / -xdev -path /usr -prune -o -type f -perm -4000 -print
sudo chmod u-s /opt/legacy/bin/oldtool

# Day 0 as the last change means that the password is too old. passwd -e does the same.
sudo chage -d 0 leo
echo 'leo hard nproc 50' | sudo tee /etc/security/limits.d/leo.conf

# visudo -f /etc/sudoers.d/leo checks the syntax before it saves. A broken file can lock you out.
echo 'leo ALL=(root) NOPASSWD: /usr/bin/systemctl restart cron' | sudo tee /etc/sudoers.d/leo
sudo chmod 440 /etc/sudoers.d/leo
sudo visudo -c
sudo -l -U leo

sudo ss -tlnp
port=$(sudo ss -tlnH | grep -oE '127.0.0.1:8[0-9]{3}' | cut -d : -f 2)
sudo lsof -nP -iTCP:"$port"
cat >~/answers <<END
open_port = $port
port_user = $(sudo lsof -nP -iTCP:"$port" -sTCP:LISTEN | awk 'NR == 2 { print $3 }')
END
