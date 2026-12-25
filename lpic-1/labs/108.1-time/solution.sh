sudo sed -i -E 's/^(pool|server|peer) .*/pool pool.ntp.org iburst/' /etc/chrony/chrony.conf
echo 'allow 10.0.3.0/24' | sudo tee -a /etc/chrony/chrony.conf

sudo systemctl enable chrony
sudo systemctl restart chrony
chronyc sources

sudo timedatectl set-local-rtc 0
sudo hwclock --systohc --utc
timedatectl

cat >~/answers <<'END'
ntp_port = 123
ntpd_config = /etc/ntp.conf
END
