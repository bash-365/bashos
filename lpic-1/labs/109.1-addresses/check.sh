is() { ok "$1 is right" "[ \"\$(answer $1)\" = '$2' ]"; }
is network 192.168.37.128
is broadcast 192.168.37.191
is hosts 30
is mask 255.255.240.0
is prefix 29
is private 172.20.0.5
is ipv6 2001:db8::ff00:42:8329
is ldaps 636
is imaps 993
is snmp_trap 162
finish
