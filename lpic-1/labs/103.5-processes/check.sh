ok 'no alpha is running' '! pgrep -x alpha'
ok 'stubborn is gone' '! pgrep -x stubborn'
ok 'gamma still exists' 'pgrep -x gamma'
ok 'gamma is paused' '[ "$(ps -o stat= -p "$(pgrep -x gamma)" | cut -c1)" = T ]'
ok 'longjob is running' 'pgrep -u student -x longjob'
# The lowest bit of SigIgn is SIGHUP, the signal that a closing terminal sends.
ok 'longjob survives a logout' \
  'pid=$(pgrep -o -u student -x longjob); (( 0x$(sed -n "s/^SigIgn:[[:space:]]*//p" /proc/$pid/status) & 1 )) || [ "$(ps -o tty= -p $pid)" = "?" ]'
ok '~/longjob.log is being written' 'grep -q : "$S/longjob.log"'
ok 'there is a tmux session exam' 'runuser -u student -- tmux has-session -t exam'
finish
