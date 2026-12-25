rm -rf /etc/lpic1-inventory.conf "${S:?}/cmdline.txt" "${S:?}/warnings.txt"
cat >/etc/systemd/system/inventory.service <<'END'
[Unit]
Description=Inventory agent

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/cat /etc/lpic1-inventory.conf

[Install]
WantedBy=multi-user.target
END
systemctl daemon-reload
systemctl enable -q inventory.service
systemctl restart inventory.service 2>/dev/null || true
blank_answers firmware init failed_unit missing_file
