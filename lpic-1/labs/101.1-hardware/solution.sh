# lsusb lists USB devices with their IDs; lspci lists the PCI bus.
lsusb
lspci
cat >~/answers <<END
usb_id = $(lsusb | grep HARDDRIVE | grep -oE '[0-9a-f]{4}:[0-9a-f]{4}')
network_cards = $(lspci | grep -c 'Ethernet controller')
END

# Options for a module go in /etc/modprobe.d, modules to load at boot in /etc/modules-load.d.
echo 'options brd rd_nr=2' | sudo tee /etc/modprobe.d/ramdisk.conf
echo brd | sudo tee /etc/modules-load.d/ramdisk.conf
echo 'blacklist pcspkr' | sudo tee /etc/modprobe.d/no-pcspkr.conf

# modprobe reads the options from the file, so this also tests it.
sudo modprobe brd
ls /dev/ram*
cat /sys/module/brd/parameters/rd_nr
