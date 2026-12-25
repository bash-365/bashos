server=$(awk '/^nameserver/ { print $2; exit }' /etc/resolv.conf)
ok 'both names are in /etc/hosts' 'grep -E "^10\.50\.0\.10[[:space:]]" /etc/hosts | grep -w "intranet.lpic1.test" | grep -E "[[:space:]]intranet([[:space:]]|$)"'
ok 'they resolve' '[ "$(getent hosts intranet | cut -d " " -f 1)" = 10.50.0.10 ] && getent hosts intranet.lpic1.test'
ok 'files come before DNS' 'grep -E "^hosts:.*files.*dns" /etc/nsswitch.conf'
ok 'other names still resolve through DNS' 'getent hosts rocky'
ok 'nameserver is right' '[ "$(answer nameserver)" = "$server" ]'
ok 'rocky_address is right' '[ "$(answer rocky_address)" = "$(dig +short +search @$server rocky | head -n 1)" ]'
ok 'lpic1.test is searched' 'grep -E "^search.*[[:space:]]lpic1\.test([[:space:]]|$)" /etc/resolv.conf'
ok 'the search list kept its old entries' '[ "$(grep -c "^search" /etc/resolv.conf)" = 1 ] && grep -E "^search.*dns\.podman" /etc/resolv.conf'
finish
