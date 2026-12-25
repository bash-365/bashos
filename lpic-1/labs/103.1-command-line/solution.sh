cd ~/shell
# Quotes stop the shell from expanding the asterisk to every name in the directory.
rm '*'

# Inside double quotes, $ and " still need a backslash. The apostrophe does not.
echo "It's \"100%\" of \$HOME" >'price $5.txt'

# An assignment in front of a command puts the variable into that command's environment only.
STAGE=exam /opt/tools/bin/stage >~/code.txt

type cd
cat >~/answers <<END
cd_type = $(type -t cd)
kernel_release = $(uname -r)
END
