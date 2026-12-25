ok 'usb_id is right' '[ "$(answer usb_id)" = "$(lsusb | sed -n "s/.*ID \([0-9a-f:]*\) QEMU.*HARDDRIVE.*/\1/p")" ]'
ok 'network_cards is right' '[ "$(answer network_cards)" = "$(lspci | grep -c "Ethernet controller")" ]'
ok 'brd is loaded' 'lsmod | grep "^brd "'
ok 'there are two RAM disks' '[ "$(cd /dev && echo ram*)" = "ram0 ram1" ]'
ok 'brd loads at every boot' 'grep -hsxE "[[:space:]]*brd[[:space:]]*" /etc/modules /etc/modules-load.d/*.conf'
ok 'brd always gets its option' 'modprobe -c | grep -E "^options brd .*rd_nr=2"'
ok 'pcspkr does not load automatically' 'modprobe -c | grep -E "^(blacklist pcspkr|install pcspkr /bin/(false|true))"'
finish
