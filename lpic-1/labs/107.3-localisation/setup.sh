ln -sf /usr/share/zoneinfo/Etc/UTC /etc/localtime
echo Etc/UTC >/etc/timezone
original /etc/locale.gen
: >/etc/locale.conf # /etc/default/locale is a link to it
locale-gen >/dev/null
rm -f "${S:?}/menu.txt" "${S:?}/tokyo.txt"
printf 'Cr\350me br\373l\351e 4 \243\nJalape\361o 2 \243\n' >"$S/menu-latin1.txt"
chown student: "$S/menu-latin1.txt"
