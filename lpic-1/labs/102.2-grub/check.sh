cfg=/boot/grub/grub.cfg
ok 'the menu waits 10 seconds' 'grep -E "^[[:space:]]*set timeout=10$" $cfg'
ok 'the kernel gets panic=30' 'grep -E "^[[:space:]]*linux[[:space:]].*[[:space:]]panic=30" $cfg'
ok 'the other options are still there' 'grep -E "^[[:space:]]*linux[[:space:]].*panic=30" $cfg | grep "console=ttyS0"'
ok 'there is an entry Power off that halts' 'sed -n "/^menuentry [\"'\'']Power off[\"'\'']/,/^}/p" $cfg | grep -w halt'
ok 'the configuration has no syntax errors' 'grub-script-check $cfg'
ok 'the settings are in the source files, so they last' 'grep -rq "panic=30" /etc/default/grub /etc/default/grub.d && grep -q "Power off" /etc/grub.d/*'
finish
