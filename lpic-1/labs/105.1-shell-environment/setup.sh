original /etc/profile /home/student/.profile /home/student/.bashrc
grep -ls /opt/tools /etc/profile.d/* | xargs -r rm -f
rm -rf /etc/skel/bin /etc/skel/WELCOME.txt
rm -f "${S:?}"/{.bash_profile,.bash_login,.bash_aliases}
mkdir -p /opt/tools/bin
printf '#!/bin/sh\necho "the tools are in your PATH"\n' >/opt/tools/bin/toolcheck
chmod 755 /opt/tools/bin/toolcheck
