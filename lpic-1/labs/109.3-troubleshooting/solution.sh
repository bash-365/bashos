sudo ip address add 10.50.0.2/24 dev lab0
sudo ip link set lab0 up
sudo ip route add 10.60.0.0/16 via 10.50.0.1

# `ip route get` shows which route the kernel uses for an address.
address=$(getent ahostsv4 rocky | head -n 1 | cut -d ' ' -f 1)
ip route get "$address" || true
ip route
sudo ip route delete blackhole "$address"
ping -c 1 rocky

# -t TCP, -l listening, -n numbers, -p programs. The program needs root.
sudo ss -tlnp
line=$(sudo ss -tlnpH | grep -E ':7[0-9]{3} ')
cat >~/answers <<END
port = $(grep -oE ':7[0-9]{3} ' <<<"$line" | tr -d ': ')
program = $(grep -oE '\(\("[^"]+' <<<"$line" | tr -d '("')
END
cat ~/answers
