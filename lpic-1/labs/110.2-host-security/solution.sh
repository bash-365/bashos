sudo ss -tlnp
systemctl list-sockets
# The socket is what listens, so disable that unit. The service only runs during a connection.
sudo systemctl disable --now echo-legacy.socket

# An empty second field in /etc/shadow means: no password needed.
sudo awk -F : '$2 == "" { print $1 }' /etc/shadow
sudo passwd -l kiosk

awk -F : '$3 == 0 { print $1 }' /etc/passwd
# userdel without -r keeps the home directory. -f, because processes with the UID 0 are running.
sudo userdel -f toor

# hosts.allow is read first, and the first match decides.
echo 'sshd: 10.0.0.0/255.0.0.0' | sudo tee -a /etc/hosts.allow
echo 'sshd: ALL' | sudo tee -a /etc/hosts.deny
sudo tcpdmatch sshd 192.0.2.1

echo 'nologin_file = /etc/nologin' >~/answers
