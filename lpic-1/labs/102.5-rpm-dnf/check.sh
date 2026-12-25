ok 'tree is installed' 'rpm -q tree'
ok 'ps_package is right' '[ "$(answer ps_package)" = "$(rpm -qf --qf "%{NAME}" /usr/bin/ps)" ]'
ok 'sshd_unit is right' '[ "$(answer sshd_unit)" = "$(rpm -ql openssh-server | grep "/sshd\.service$")" ]'
ok 'zip is unpacked in ~/unpacked' '[ -x "$S/unpacked/usr/bin/zip" ]'
ok 'zip is not installed' '! rpm -q zip'
ok 'the files of lsof are as the package says' '[ -z "$(rpm -V lsof)" ]'
ok 'the repository lab exists and is disabled' 'dnf -q repolist --disabled | grep "^lab  *Lab packages"'
ok 'it has the URL and checks signatures' \
  'dnf config-manager --dump lab | grep -x "baseurl = file:///srv/repo" && dnf config-manager --dump lab | grep -x "gpgcheck = 1"'
finish
