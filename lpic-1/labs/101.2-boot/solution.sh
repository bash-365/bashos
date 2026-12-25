# This directory exists only after a UEFI boot.
[ -d /sys/firmware/efi ] && firmware=UEFI || firmware=BIOS

# The list of failed units, then what the journal says about the one in it.
systemctl --failed
sudo journalctl -b -u inventory.service

cat >~/answers <<END
firmware = $firmware
init = $(ps -o comm= -p 1)
failed_unit = inventory.service
missing_file = /etc/lpic1-inventory.conf
END

cat /proc/cmdline >~/cmdline.txt
# -k: kernel messages, -b: this boot, -p: this priority and worse
sudo journalctl -k -b -p warning --no-pager >~/warnings.txt

sudo touch /etc/lpic1-inventory.conf
sudo systemctl restart inventory.service
