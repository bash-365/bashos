lsblk -f
sudo mkdir -p /srv/projects /srv/archive /media/stick

# The last two fields: 0 for dump, and the order of the check at boot (0 for none; XFS needs none).
sudo tee -a /etc/fstab <<END
UUID=$(sudo blkid -s UUID -o value /dev/vdb) /srv/projects ext4 defaults,nosuid 0 2
LABEL=archive /srv/archive xfs ro 0 0
LABEL=STICK /media/stick vfat noauto,user 0 0
END

# systemd makes mount units from fstab, so it has to read the file again.
sudo systemctl daemon-reload
sudo findmnt --verify

# -a mounts everything in fstab that is not marked noauto.
sudo mount -a
findmnt /srv/projects
findmnt /srv/archive
