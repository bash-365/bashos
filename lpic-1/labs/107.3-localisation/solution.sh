# This sets the link /etc/localtime. By hand: ln -sf /usr/share/zoneinfo/Europe/Lisbon /etc/localtime
sudo timedatectl set-timezone Europe/Lisbon
date

# Debian generates only the locales listed in /etc/locale.gen.
sudo sed -i 's/^# *\(de_DE.UTF-8 UTF-8\)/\1/' /etc/locale.gen
sudo locale-gen
sudo update-locale LANG=de_DE.UTF-8

iconv -f ISO-8859-1 -t UTF-8 ~/menu-latin1.txt >~/menu.txt
file ~/menu-latin1.txt ~/menu.txt

# LC_ALL overrides LANG and every other LC_ variable.
TZ=Asia/Tokyo LC_ALL=C date -d @1700000000 >~/tokyo.txt
