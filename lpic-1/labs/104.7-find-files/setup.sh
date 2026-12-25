original /etc/updatedb.conf
rm -rf /srv/library
mkdir -p /srv/library/private
touch /srv/library/atlas-of-linux.txt /srv/library/private/secret-diary.txt
updatedb --prunepaths '/srv /tmp /var/spool /media'
blank_answers chage_program passwd_manual logs config own_software runtime vendor_software
