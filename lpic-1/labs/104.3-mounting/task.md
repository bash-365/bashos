---
machines: vm
---
# Mount filesystems at boot and by hand

Objective 104.3

There is an ext4 filesystem on `/dev/vdb`, an XFS filesystem with the label `archive` on `/dev/vdc`, and a VFAT filesystem on the USB stick, `/dev/sda`. Set up `/etc/fstab` so that:

1. `/dev/vdb` is mounted on `/srv/projects` at every boot, named by its UUID, and without honouring SUID bits.
2. `/dev/vdc` is mounted on `/srv/archive` at every boot, named by its label, and read-only.
3. The stick is not mounted at boot, but any user can mount it with `mount /media/stick`.

Create the mount points, and mount the first two now, using your new entries. Leave the stick unmounted.

Useful: `blkid`, `lsblk -f`, `mount -a`, `findmnt --verify`, fstab(5), mount(8)

A mistake in `/etc/fstab` can stop the boot. Check it first, then run `sudo reboot` and see whether it works.
