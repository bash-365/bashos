ok 'the hostname is clone1' '[ "$(hostnamectl hostname)" = clone1 ] && grep -x clone1 /etc/hostname'
ok 'the machine ID is new' 'grep -xE "[0-9a-f]{32}" /etc/machine-id && ! cmp -s /etc/machine-id "$KEEP/clone/machine-id"'
ok 'D-Bus uses the same ID' 'cmp /etc/machine-id /var/lib/dbus/machine-id'
for type in rsa ecdsa ed25519; do
  ok "the $type host key is new" "ssh-keygen -lf /etc/ssh/ssh_host_${type}_key && ! cmp -s /etc/ssh/ssh_host_${type}_key.pub $KEEP/clone/ssh_host_${type}_key.pub"
done
ok 'the SSH server runs' 'sshd -t && systemctl is-active ssh'
finish
