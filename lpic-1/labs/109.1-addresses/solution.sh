# A /26 leaves 6 bits for hosts, so networks start at every multiple of 64: 0, 64, 128, 192.
# 140 is in the one from 128 to 191. The first address is the network, the last the broadcast.
# A /27 leaves 5 bits: 2^5 = 32, minus network and broadcast.
# A /20 is 8 + 8 + 4 bits, and four bits set are 128 + 64 + 32 + 16 = 240.
# 248 is 5 bits set: 24 + 5 = 29.
# Private: 10.0.0.0/8, 172.16.0.0/12 (172.16 to 172.31) and 192.168.0.0/16.
# IPv6: drop leading zeros, and replace the longest run of zero groups by :: once.
grep -wE '^(ldaps|imaps|snmp-trap)' /etc/services
cat >~/answers <<'END'
network = 192.168.37.128
broadcast = 192.168.37.191
hosts = 30
mask = 255.255.240.0
prefix = 29
private = 172.20.0.5
ipv6 = 2001:db8::ff00:42:8329
ldaps = 636
imaps = 993
snmp_trap = 162
END
