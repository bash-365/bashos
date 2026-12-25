original /home/student/.profile /home/student/.bashrc
rm -f "${S:?}"/{.bash_profile,.bash_login}
rm -rf /srv/team
getent group dev >/dev/null || groupadd dev
for user in anna ben; do
  id "$user" >/dev/null 2>&1 || useradd -m -s /bin/bash "$user"
  usermod -aG dev "$user"
done
echo 'the plan' >/srv/plan.txt
chown root:root /srv/plan.txt
chmod 777 /srv/plan.txt
install -m 755 /usr/bin/id /usr/local/bin/show-id
