# The address, the full name, then short names.
echo '10.50.0.10 intranet.lpic1.test intranet' | sudo tee -a /etc/hosts

# getent asks like a program does. host and dig ask DNS only, and never read /etc/hosts.
getent hosts intranet || echo 'not found'
grep ^hosts /etc/nsswitch.conf
sudo sed -i 's/^hosts:.*/hosts: files dns/' /etc/nsswitch.conf
getent hosts intranet

cat /etc/resolv.conf
server=$(awk '/^nameserver/ { print $2; exit }' /etc/resolv.conf)
cat >~/answers <<END
nameserver = $server
rocky_address = $(dig +short +search "@$server" rocky | head -n 1)
END

# Only the last search line counts, so extend the line instead of adding one.
new=$(sed 's/^search.*/& lpic1.test/' /etc/resolv.conf)
echo "$new" | sudo tee /etc/resolv.conf
