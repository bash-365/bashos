original /etc/hosts
hostnamectl set-hostname vm
nmcli -t -f NAME connection show | grep -vx lo | while read -r name; do nmcli -w 5 connection delete "$name"; done >/dev/null
