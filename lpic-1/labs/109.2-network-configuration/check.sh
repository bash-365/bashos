card=$(ip -o link | sed -n 's/^[0-9]*: \([^:]*\):.*52:54:00:4c:50:02.*/\1/p')
get() { nmcli -g "$1" connection show lab; }
ok 'the connection lab belongs to the second card' '[ "$(get GENERAL.DEVICES)" = "$card" ] || [ "$(get connection.interface-name)" = "$card" ]'
ok 'it has a fixed address, without DHCP' '[ "$(get ipv4.method)" = manual ] && [ "$(get ipv4.addresses)" = 10.0.3.50/24 ]'
ok 'it has the DNS server' '[ "$(get ipv4.dns)" = 10.0.3.3 ]'
ok 'it comes up at boot' '[ "$(get connection.autoconnect)" = yes ]'
ok 'it is active' 'ip -4 -o address show dev "$card" | grep "10.0.3.50/24"'
ok 'the hostname is server1' '[ "$(hostname)" = server1 ] && [ "$(cat /etc/hostname)" = server1 ]'
ok 'gateway resolves to 10.0.3.2' '[ "$(getent ahostsv4 gateway | head -n 1 | cut -d " " -f 1)" = 10.0.3.2 ] && grep -w gateway /etc/hosts'
finish
