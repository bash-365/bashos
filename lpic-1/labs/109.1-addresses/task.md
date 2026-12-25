---
machines: debian
---
# Work out networks, addresses and ports

Objective 109.1

Fill in `~/answers`. Work out the addresses by hand: the exam gives you no calculator.

- `network`: the network address of the host `192.168.37.140/26`
- `broadcast`: the broadcast address of that network
- `hosts`: how many hosts fit in a `/27` network
- `mask`: the netmask of a `/20` network, in dotted decimal form
- `prefix`: the prefix length that matches the netmask `255.255.255.248`
- `private`: which one of these addresses is private: `172.32.0.5`, `172.20.0.5`, `192.169.0.5`, `11.0.0.5`
- `ipv6`: the shortest form of `2001:0db8:0000:0000:0000:ff00:0042:8329`
- `ldaps`, `imaps`, `snmp_trap`: the port number of each service

Useful: `/etc/services`, `getent services`
