ip link delete lab0 2>/dev/null || true
ip link add lab0 type veth peer name lab1
ip link set lab1 up
rocky=$(getent ahostsv4 rocky | head -n 1 | cut -d ' ' -f 1)
ip route replace blackhole "$rocky/32"
pkill -x watchpost || true
install -m 755 "$(readlink -f /usr/bin/nc)" /usr/local/bin/watchpost
systemd-run -q --collect /usr/local/bin/watchpost -lk 127.0.0.1 $((7000 + RANDOM % 1000))
sleep 0.3
blank_answers port program
