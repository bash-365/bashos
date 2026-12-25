sudo zypper --non-interactive install tree

# zypper has no command for this; it is an RPM system, so ask rpm.
echo "ps_package = $(rpm -qf --queryformat '%{NAME}' /usr/bin/ps)" >~/answers

sudo zypper addlock nano
zypper locks

sudo zypper addrepo --disable dir:///srv/repo lab
zypper repos
