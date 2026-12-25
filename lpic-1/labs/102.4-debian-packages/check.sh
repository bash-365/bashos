state() { dpkg-query -W -f '${db:Status-Abbrev}' "$1"; }
ok 'tree is installed' '[ "$(state tree)" = "ii " ]'
ok 'pgrep_package is right' '[ "$(answer pgrep_package)" = procps ]'
ok 'cron_config is right' '[ "$(answer cron_config)" = /etc/default/cron ]'
ok 'nothing is left of colordiff' '[ ! -e /etc/colordiffrc ] && ! state colordiff | grep "^rc"'
ok 'the files of bc are the original ones' '[ "$(state bc)" = "ii " ] && [ -z "$(dpkg -V bc)" ]'
ok 'nano stays at its version' 'apt-mark showhold | grep -x nano'
finish
