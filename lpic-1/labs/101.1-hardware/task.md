---
machines: vm
---
# Find the hardware and control kernel modules

Objective 101.1

1. Fill in `~/answers`:
   - `usb_id`: the vendor and product ID of the USB storage device, as `1234:abcd`
   - `network_cards`: how many Ethernet controllers are on the PCI bus
2. Load the kernel module `brd`, which provides RAM disks, with the option `rd_nr=2`. Then `/dev/ram0` and `/dev/ram1` exist, and no others.
3. Make both permanent: the module must load at every boot, with that option.
4. Keep the module `pcspkr` from being loaded automatically.

Useful: `lsusb`, `lspci`, `lsmod`, `modinfo`, `modprobe`, modprobe.d(5), modules-load.d(5)
