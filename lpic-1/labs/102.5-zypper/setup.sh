mkdir -p /srv/repo
if rpm -q tree >/dev/null; then zypper -q -n remove tree; fi
zypper -q -n removelock nano || true
zypper -q -n removerepo lab || true
blank_answers ps_package
