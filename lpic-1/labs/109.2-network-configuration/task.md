---
machines: vm
---
# Configure the network permanently with NetworkManager

Objective 109.2

This machine has two network cards. You are connected through `mgmt0`; leave that one alone. The other one is yours. It has the MAC address `52:54:00:4c:50:02`.

1. Create a NetworkManager connection named `lab` for the second card:
   - the fixed address `10.0.3.50/24`, and no DHCP
   - the DNS server `10.0.3.3`
   - it must come up by itself at boot
2. Activate it.
3. Set the hostname `server1` permanently.
4. Make the name `gateway` resolve to `10.0.3.2` on this machine, without DNS.

Useful: `ip link`, `nmcli device`, `nmcli connection add help`, `nmcli connection modify`, `hostnamectl`, `/etc/hosts`
