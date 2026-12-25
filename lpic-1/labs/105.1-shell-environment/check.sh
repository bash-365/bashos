interactive() { runuser -u student -- env -i HOME="$S" TERM=dumb PATH=/usr/bin:/bin bash -ic "$1"; }
# -f, because a session of the last check may still be closing.
userdel -rf lpic1-new 2>/dev/null
useradd -m -s /bin/bash lpic1-new
ok 'student finds the programs in /opt/tools/bin' 'as_student toolcheck'
ok 'a new user finds them too' 'runuser -l lpic1-new -c toolcheck'
ok 'the rest of the PATH is still there' 'as_student "command -v ls"'
ok 'll is an alias for ls -l' 'interactive "alias ll" | grep "ls -l"'
ok 'mkcd creates a directory and enters it' \
  'd=$(mktemp -d); chown student $d; [ "$(interactive "mkcd \"$d/one/two three\" && pwd" 2>/dev/null)" = "$d/one/two three" ]'
ok 'programs see PAGER=less' 'as_student "env" | grep -x "PAGER=less"'
ok 'a new account has bin and WELCOME.txt' '[ -d /home/lpic1-new/bin ] && [ -f /home/lpic1-new/WELCOME.txt ]'
userdel -rf lpic1-new 2>/dev/null
finish
