hostnamectl set-hostname vm
[ -s /etc/machine-id ] || systemd-machine-id-setup
ssh-keygen -A >/dev/null
mkdir -p "$KEEP/clone"
cp /etc/machine-id /etc/ssh/ssh_host_*_key.pub "$KEEP/clone/"
