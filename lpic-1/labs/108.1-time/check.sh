conf() { cat /etc/chrony/chrony.conf /etc/chrony/conf.d/*.conf /etc/chrony/sources.d/*.sources 2>/dev/null | sed 's/[#!;%].*//'; }
ok 'chrony uses the pool, with iburst' 'conf | grep -E "^[[:space:]]*pool[[:space:]]+pool\.ntp\.org[[:space:]].*iburst"'
ok 'it uses no other source' '[ "$(conf | grep -cE "^[[:space:]]*(pool|server|peer)[[:space:]]")" = 1 ]'
ok 'clients in 10.0.3.0/24 may ask' 'conf | grep -E "^[[:space:]]*allow[[:space:]]+10\.0\.3(\.0)?/24"'
ok 'chrony runs now and at boot' 'systemctl is-active chrony && systemctl is-enabled chrony'
ok 'the running chrony has the new settings' 'chronyc accheck 10.0.3.77 | grep "allowed"'
ok 'the hardware clock is in UTC' '[ "$(timedatectl show -P LocalRTC)" = no ]'
ok 'the hardware clock has the right time' 'rtc=$(date -d "$(hwclock --show --utc)" +%s); d=$((rtc - $(date +%s))); [ ${d#-} -lt 60 ]'
ok 'ntp_port is right' '[ "$(answer ntp_port)" = 123 ]'
ok 'ntpd_config is right' '[ "$(answer ntpd_config)" = /etc/ntp.conf ]'
finish
