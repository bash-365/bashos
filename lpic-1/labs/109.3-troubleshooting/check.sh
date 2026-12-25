listening() { ss -tlnpH | grep '"watchpost"'; }
ok 'lab0 is up' 'ip -o link show lab0 | grep "[<,]UP[,>]"'
ok 'lab0 has the address 10.50.0.2/24' 'ip -4 -o address show dev lab0 | grep -w "10.50.0.2/24"'
ok '10.60.0.0/16 goes through 10.50.0.1' 'ip route show 10.60.0.0/16 | grep "via 10.50.0.1 dev lab0"'
ok 'rocky answers' 'ping -c 1 -W 2 rocky'
ok 'port is right' 'listening | grep ":$(answer port) "'
ok 'program is right' '[ "$(answer program)" = watchpost ]'
finish
