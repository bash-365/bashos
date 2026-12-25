sudo mkdir /srv/team
sudo chgrp dev /srv/team
# 2000 is SGID: new files get the directory's group. 1000 is the sticky bit: only owners delete.
sudo chmod 3770 /srv/team
ls -ld /srv/team

sudo chown anna:dev /srv/plan.txt
sudo chmod u=rw,g=r,o= /srv/plan.txt

sudo chmod u+s /usr/local/bin/show-id
/usr/local/bin/show-id

# The mask names the bits to leave out: 666 without 027 is 640, 777 without 027 is 750.
echo 'umask 027' >>~/.profile
