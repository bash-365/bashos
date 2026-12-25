sudo yum install -y tree

# -q asks: f for the package of a file, l for the files of a package.
cat >~/answers <<END
ps_package = $(rpm -qf --queryformat '%{NAME}' /usr/bin/ps)
sshd_unit = $(rpm -ql openssh-server | grep '/sshd\.service$')
END

# rpm2cpio turns the package into a cpio archive. -i extracts, -d creates the directories.
mkdir -p ~/unpacked
cd ~/unpacked
rpm2cpio ~/rpms/zip-*.rpm | cpio -id

# M in the output means that the mode differs.
rpm -V lsof || true
sudo rpm --setperms lsof

sudo tee /etc/yum.repos.d/lab.repo <<'END'
[lab]
name=Lab packages
baseurl=file:///srv/repo
enabled=0
gpgcheck=1
END
yum repolist --all
