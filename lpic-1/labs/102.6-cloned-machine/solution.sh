sudo hostnamectl set-hostname clone1

# /var/lib/dbus/machine-id is a link to this file on Debian, so there is one ID to replace.
ls -l /var/lib/dbus/machine-id
sudo rm /etc/machine-id
sudo systemd-machine-id-setup

# -A creates every host key that is missing. On Debian, dpkg-reconfigure openssh-server does too.
sudo rm /etc/ssh/ssh_host_*
sudo ssh-keygen -A
sudo systemctl restart ssh
