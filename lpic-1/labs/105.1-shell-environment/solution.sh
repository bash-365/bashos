# At login, /etc/profile runs the *.sh files in this directory, for every user.
echo 'PATH="$PATH:/opt/tools/bin"' | sudo tee /etc/profile.d/tools.sh

# Login shells read ~/.profile, interactive ones that are not login shells ~/.bashrc.
# Debian's ~/.profile reads ~/.bashrc as well, so aliases and functions belong there.
cat >>~/.bashrc <<'END'
alias ll='ls -l'
mkcd() {
  mkdir -p -- "$1" && cd -- "$1"
}
END

# Without export, only the shell itself would know the variable.
echo 'export PAGER=less' >>~/.profile

# useradd -m copies /etc/skel into each new home directory.
sudo mkdir /etc/skel/bin
echo 'Welcome to this server.' | sudo tee /etc/skel/WELCOME.txt
