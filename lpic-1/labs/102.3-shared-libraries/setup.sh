original /etc/ld.so.conf
grep -ls /opt /etc/ld.so.conf.d/* | xargs -r rm -f
rm -rf /opt/greet
install -D -m 755 /usr/local/share/lpic1/greet /usr/local/bin/greet
install -D -m 644 /usr/local/share/lpic1/libgreet.so.1.0 /opt/greet/lib/libgreet.so.1.0
find /usr/local/lib /usr/lib /lib -name 'libgreet*' -delete
ldconfig
blank_answers missing_library
