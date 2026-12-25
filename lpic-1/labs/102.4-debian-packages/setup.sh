export DEBIAN_FRONTEND=noninteractive
apt-get -qq update
apt-mark -qq unhold nano
apt-get -qq -y purge tree
apt-get -qq -y install --no-install-recommends colordiff bc
apt-get -qq -y remove colordiff
echo 'changed after installation' >>/usr/share/man/man1/bc.1.gz
blank_answers pgrep_package cron_config
