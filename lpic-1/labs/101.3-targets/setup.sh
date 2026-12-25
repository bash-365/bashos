shutdown -c 2>/dev/null || true
systemctl unmask -q ctrl-alt-del.target
systemctl set-default -q graphical.target
blank_answers runlevel_1
