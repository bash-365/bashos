# Topic 109: Networking Fundamentals

> Exam 102, 14 questions: addresses, ports and protocols, a network configuration that lasts, finding faults, and DNS on the client.

This topic elsewhere: the quest [The Roads Between](https://it-journey.dev/quests/1000/paladins-oath-09-the-roads-between/), the business guide [Network and host checks you can repeat](https://www.bash-365.com/tools/business/network-and-host-checks/), and the satire [The commands that left your server](https://lifehacker.dev/hacks/linux-exam-commands-that-left-your-server/).

## 109.1 Fundamentals of internet protocols

Weight 4 · [lab](../labs/109.1-addresses/task.md)

| Protocol | What it does |
| --- | --- |
| IP | Brings packets from host to host, without a guarantee |
| TCP | Connections: everything arrives, in order, or you hear about it |
| UDP | Single messages, no guarantee, little overhead: DNS, NTP, streaming |
| ICMP | Messages about the network: ping, `destination unreachable` |

**IPv4** addresses have 32 bits. The mask, or the prefix length (CIDR), says how many of them name the network.

| Prefix | Mask | Addresses | Hosts |
| --- | --- | --- | --- |
| /8 | 255.0.0.0 | 16,777,216 | 16,777,214 |
| /16 | 255.255.0.0 | 65,536 | 65,534 |
| /18 | 255.255.192.0 | 16,384 | 16,382 |
| /22 | 255.255.252.0 | 1,024 | 1,022 |
| /24 | 255.255.255.0 | 256 | 254 |
| /25 | 255.255.255.128 | 128 | 126 |
| /26 | 255.255.255.192 | 64 | 62 |
| /27 | 255.255.255.224 | 32 | 30 |
| /28 | 255.255.255.240 | 16 | 14 |
| /29 | 255.255.255.248 | 8 | 6 |
| /30 | 255.255.255.252 | 4 | 2 |

**Subnetting without a calculator.** The network of 192.168.37.140/26: a /26 has blocks of 64 addresses. They begin at 0, 64, 128 and 192, so 140 is in the one from 128 to 191. The first address, .128, is the network, the last, .191, the broadcast address, and .129 to .190 are hosts.

**Private** (RFC 1918), not routed on the internet: `10.0.0.0/8`, `172.16.0.0/12` (up to 172.31.255.255), `192.168.0.0/16`. Also special: `127.0.0.0/8` loopback, `169.254.0.0/16` link-local, when DHCP has failed.

**IPv6** addresses have 128 bits, in eight groups. Leading zeros may be left out, and `::` stands for one run of zero groups: `2001:db8::1`. A network usually has the prefix /64.

| Address | Meaning |
| --- | --- |
| `::1` | Loopback |
| `fe80::/10` | Link-local: every interface has one |
| `fc00::/7` | Unique local, like the private addresses of IPv4 |
| `2000::/3` | Global |
| `ff00::/8` | Multicast. There is no broadcast in IPv6 |

Hosts can make up their address from the prefix that a router announces (SLAAC), so DHCPv6 is optional.

**Ports**, from `/etc/services`. Ports below 1024 need root:

| Port | Service | Port | Service |
| --- | --- | --- | --- |
| 20, 21 | FTP: data, control | 161, 162 | SNMP, SNMP traps |
| 22 | SSH | 389 | LDAP |
| 23 | Telnet | 443 | HTTPS |
| 25 | SMTP | 465 | SMTP with TLS |
| 53 | DNS, UDP and TCP | 514 | syslog (UDP) |
| 80 | HTTP | 636 | LDAPS |
| 110 | POP3 | 993 | IMAPS |
| 123 | NTP | 995 | POP3S |
| 139 | NetBIOS (Samba) | 143 | IMAP |

## 109.2 Persistent network configuration

Weight 4 · [lab](../labs/109.2-network-configuration/task.md)

| File | Content |
| --- | --- |
| `/etc/hostname` | The name of this machine |
| `/etc/hosts` | Names for addresses, without DNS: `10.50.0.10 intranet.lan intranet` |
| `/etc/nsswitch.conf` | Where names are looked up, in which order: `hosts: files dns` |
| `/etc/resolv.conf` | `nameserver 192.0.2.53`, `search example.org`. Often written by NetworkManager or systemd-resolved |

`hostnamectl set-hostname server1` sets the name now and permanently.

**NetworkManager** keeps connections (settings) apart from devices (cards):

```bash
nmcli                                   # overview
nmcli device                            # cards and their state
nmcli connection show
nmcli connection add type ethernet ifname eth0 con-name office \
  ipv4.method manual ipv4.addresses 192.168.1.10/24 ipv4.gateway 192.168.1.1 ipv4.dns 192.168.1.1
nmcli connection modify office ipv4.method auto     # DHCP; then activate it again:
nmcli connection up office
nmcli device wifi list
nmcli device wifi connect MyNet password secret
nmcli radio wifi off
```

`nmtui` has menus for the same. The files are in `/etc/NetworkManager/system-connections/`.

**Older, by distribution.** Debian: `/etc/network/interfaces`, used by `ifup eth0` and `ifdown eth0`:

```
auto eth0
iface eth0 inet static
    address 192.168.1.10/24
    gateway 192.168.1.1
```

Red Hat: `/etc/sysconfig/network-scripts/ifcfg-eth0`. **systemd-networkd** reads `*.network` files in `/etc/systemd/network/`, and `networkctl` shows its state. It is common on servers and in containers.

Interface names such as `enp0s3` come from the place on the bus: Ethernet, PCI bus 0, slot 3. `wl` stands for Wi-Fi.

## 109.3 Basic network troubleshooting

Weight 4 · [lab](../labs/109.3-troubleshooting/task.md)

| Task | iproute2 | Legacy net-tools |
| --- | --- | --- |
| Show addresses | `ip address` (`ip a`) | `ifconfig -a` |
| Add an address | `ip address add 10.0.0.5/24 dev eth0` | `ifconfig eth0 10.0.0.5 netmask 255.255.255.0` |
| Card on or off | `ip link set eth0 up`, `down` | `ifconfig eth0 up`, or `down` |
| Show routes | `ip route` | `route -n`, `netstat -rn` |
| Default route | `ip route add default via 10.0.0.1` | `route add default gw 10.0.0.1` |
| Route to a network | `ip route add 10.60.0.0/16 via 10.0.0.2` | `route add -net 10.60.0.0/16 gw 10.0.0.2` |
| Neighbours | `ip neigh` | `arp -a` |
| Open ports | `ss -tulnp` | `netstat -tulnp` |

None of these survive a reboot. For `ss` and `netstat`: `-t` TCP, `-u` UDP, `-l` listening, `-n` numbers, `-p` programs (with `sudo` also those of other users), `-a` all.

Look for a fault from the bottom up:

1. **Link and address:** `ip a`. Is the card UP, and does it have the address you expect?
2. **Own network:** `ping` the gateway.
3. **Route:** `ip route`, `ping 9.9.9.9`. `ip route get 9.9.9.9` shows the one that is used. A route that begins with `blackhole`, `unreachable` or `prohibit` stops the packets: `ip route del` removes it. `traceroute` and `tracepath` show where packets stop. tracepath needs no root, and finds the MTU.
4. **Names:** `ping example.org`. If only this step fails, the problem is DNS: 109.4.
5. **Service:** does it listen (`ss -tlnp`), and does it answer? `netcat` tests a port: `nc -vz host 443`. `nc -l 5000` listens itself.

`ping -c 4` stops after four packets. For IPv6: `ping6` or `ping -6`, `traceroute6`, `tracepath6`, `ip -6 route`. `hostname` shows the name, `hostname -f` the full one, and `hostname -I` all addresses.

## 109.4 Configure client side DNS

Weight 2 · [lab](../labs/109.4-dns-client/task.md)

How a program finds an address: `/etc/nsswitch.conf` gives the order (`hosts: files dns`), `files` is `/etc/hosts`, and `dns` asks the servers in `/etc/resolv.conf`, three at most. `search example.org` lets you type `www` for `www.example.org`.

| Command | What it asks |
| --- | --- |
| `getent hosts NAME` | All sources, as a program would |
| `host NAME`, `host -t MX example.org`, `host NAME 9.9.9.9` | Only DNS; the last form asks a certain server |
| `dig NAME`, `dig @9.9.9.9 example.org MX`, `dig -x 192.0.2.1`, `dig +short NAME` | Only DNS, with every detail. `-x` finds the name of an address |

If getent finds a name but dig does not, it is in `/etc/hosts`. Types of records: A (IPv4), AAAA (IPv6), MX (mail), NS (name server), CNAME (another name), PTR (address to name), SOA, TXT.

**systemd-resolved** runs a small DNS server on 127.0.0.53, which `/etc/resolv.conf` then names. `resolvectl status` shows the real servers, `resolvectl query NAME` asks, and its settings are in `/etc/systemd/resolved.conf`.
