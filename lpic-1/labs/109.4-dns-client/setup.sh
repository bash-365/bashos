original /etc/hosts /etc/nsswitch.conf /etc/resolv.conf
sed -i 's/^hosts:.*/hosts:          dns/' /etc/nsswitch.conf
blank_answers nameserver rocky_address
