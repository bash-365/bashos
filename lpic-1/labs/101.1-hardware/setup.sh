modprobe -r brd 2>/dev/null || true
grep -lrsE 'brd|pcspkr' /etc/modprobe.d /etc/modules-load.d | xargs -r rm -f
original /etc/modules
blank_answers usb_id network_cards
