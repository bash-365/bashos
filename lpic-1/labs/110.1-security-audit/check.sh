rules() { sudo -l -U leo; }
ok 'oldtool has lost the SUID bit, and nothing else' '[ "$(stat -c %a /opt/legacy/bin/oldtool)" = 755 ]'
ok 'the programs in /usr kept theirs' '[ -u /usr/bin/passwd ] && [ -u /usr/bin/sudo ]'
ok 'leo has to change the password at the next login' '[ "$(getent shadow leo | cut -d : -f 3)" = 0 ]'
ok 'leo may have 50 processes' '[ "$(runuser -l leo -c "ulimit -Hu")" = 50 ]'
ok 'leo may restart cron without a password' 'rules | grep -E "NOPASSWD: /usr/bin/systemctl restart cron(\.service)?$"'
ok 'leo may do nothing else' '[ "$(rules | grep -cE "^[[:space:]]+\(")" = 1 ] && ! rules | grep -w ALL$'
ok 'the rule has its own file, and visudo -c finds no fault' 'grep -l leo /etc/sudoers.d/* && ! grep leo /etc/sudoers && visudo -c'
ok 'open_port is right' 'ss -tlnpH | grep "\"oldserver\"" | grep ":$(answer open_port) "'
ok 'port_user is right' '[ "$(answer port_user)" = games ]'
finish
