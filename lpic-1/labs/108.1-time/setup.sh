original /etc/chrony/chrony.conf
rm -f /etc/chrony/conf.d/*.conf /etc/chrony/sources.d/*.sources
systemctl disable -q --now chrony 2>/dev/null
timedatectl set-local-rtc 1 2>/dev/null
hwclock --set --date '2020-01-01 00:00:00'
blank_answers ntp_port ntpd_config
