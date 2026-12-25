# Debian also reads /etc/default/grub.d/*.cfg, after this file. Look there when a setting seems ignored.
grep -v '^#' /etc/default/grub

sudo sed -i 's/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=10/' /etc/default/grub
sudo sed -i 's/^\(GRUB_CMDLINE_LINUX="[^"]*\)"/\1 panic=30"/' /etc/default/grub

# 40_custom is copied into grub.cfg as it is.
sudo tee -a /etc/grub.d/40_custom <<'END'
menuentry "Power off" {
  halt
}
END

# Debian's update-grub is short for this. Red Hat calls it grub2-mkconfig.
sudo grub-mkconfig -o /boot/grub/grub.cfg
