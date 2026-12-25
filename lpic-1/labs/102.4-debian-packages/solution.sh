sudo apt-get install -y tree

# -S finds the package of a file, -L lists the files of a package.
dpkg -S /usr/bin/pgrep
dpkg -L cron | grep /etc
cat >~/answers <<END
pgrep_package = $(dpkg -S /usr/bin/pgrep | cut -d: -f1)
cron_config = $(dpkg -L cron | grep '^/etc/default/')
END

# "rc" in the first column: removed, configuration files remain.
dpkg -l colordiff
sudo dpkg --purge colordiff

# -V compares the files with the package's checksums. A 5 marks a file that differs.
dpkg -V bc || true
sudo apt-get install -y --reinstall bc

sudo apt-mark hold nano
