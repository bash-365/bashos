sudo systemctl set-default multi-user.target

# A masked unit cannot be started at all, not even by the kernel's Ctrl+Alt+Del event.
sudo systemctl mask ctrl-alt-del.target

# The time is in minutes. `shutdown -c` cancels it.
sudo shutdown -r +120 'Kernel update'

echo 'runlevel_1 = rescue.target' >~/answers
