firmware=BIOS
[ -d /sys/firmware/efi ] && firmware=UEFI
ok 'firmware is right' '[ "$(answer firmware)" = $firmware ]'
ok 'init is right' '[ "$(answer init)" = "$(ps -o comm= -p 1)" ]'
ok 'failed_unit is right' '[[ "$(answer failed_unit)" =~ ^inventory(\.service)?$ ]]'
ok 'missing_file is right' '[ "$(answer missing_file)" = /etc/lpic1-inventory.conf ]'
ok '~/cmdline.txt holds the kernel options' 'diff -w "$S/cmdline.txt" /proc/cmdline'
ok '~/warnings.txt holds the kernel warnings' \
  '[ -s "$S/warnings.txt" ] && diff <(head -n 5 "$S/warnings.txt" | sed "s/.*kernel: //") <(journalctl -k -b -p warning --no-pager | head -n 5 | sed "s/.*kernel: //")'
ok 'the service runs' 'systemctl is-active inventory.service'
finish
