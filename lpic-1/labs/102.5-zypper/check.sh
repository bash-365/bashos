ok 'tree is installed' 'rpm -q tree'
ok 'ps_package is right' '[ "$(answer ps_package)" = "$(rpm -qf --qf "%{NAME}" /usr/bin/ps)" ]'
ok 'nano is locked' 'zypper locks | grep -w nano'
ok 'the repository lab exists' 'zypper lr -u lab | grep -E "dir:///?srv/repo|dir:/srv/repo"'
ok 'it is disabled' 'grep -hs -A 9 "^\[lab\]" /etc/zypp/repos.d/*.repo | grep -x enabled=0'
finish
