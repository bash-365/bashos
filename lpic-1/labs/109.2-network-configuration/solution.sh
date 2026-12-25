ip -brief link
card=$(ip -brief link | awk '/52:54:00:4c:50:02/ { print $1 }')

# NetworkManager saves the connection in /etc/NetworkManager/system-connections.
sudo nmcli connection add type ethernet ifname "$card" con-name lab \
  ipv4.method manual ipv4.addresses 10.0.3.50/24 ipv4.dns 10.0.3.3 connection.autoconnect yes
sudo nmcli connection up lab
nmcli device

sudo hostnamectl set-hostname server1
echo '10.0.3.2 gateway' | sudo tee -a /etc/hosts
getent hosts gateway
