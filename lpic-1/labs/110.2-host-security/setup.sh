cat >/etc/systemd/system/echo-legacy.socket <<'END'
[Unit]
Description=Legacy echo socket

[Socket]
ListenStream=127.0.0.1:7777
Accept=yes

[Install]
WantedBy=sockets.target
END
cat >/etc/systemd/system/echo-legacy@.service <<'END'
[Unit]
Description=Legacy echo

[Service]
ExecStart=/bin/cat
StandardInput=socket
END
systemctl daemon-reload
systemctl unmask -q echo-legacy.socket
systemctl enable -q --now echo-legacy.socket
original /etc/hosts.allow /etc/hosts.deny
! id kiosk >/dev/null 2>&1 || userdel -r kiosk 2>/dev/null
useradd -m -s /bin/bash kiosk
passwd -qd kiosk
sed -i '/^toor:/d' /etc/passwd /etc/shadow
useradd -o -u 0 -g 0 -M -d /root -s /bin/bash toor 2>/dev/null
blank_answers nologin_file
