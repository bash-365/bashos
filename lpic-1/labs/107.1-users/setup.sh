for user in maria backupbot leo temp gone; do
  ! id "$user" >/dev/null 2>&1 || userdel -r "$user" 2>/dev/null
done
for group in ops oldteam newteam; do ! getent group "$group" >/dev/null || groupdel "$group"; done
groupadd oldteam
for user in leo temp gone; do useradd -m -s /bin/bash -G oldteam "$user"; done
printf 'leo:lpic1\ntemp:lpic1\n' | chpasswd
