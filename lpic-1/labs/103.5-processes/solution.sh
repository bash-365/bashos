pgrep -a -u student

# pkill sends SIGTERM (15) unless told otherwise. killall alpha does the same.
pkill -x alpha

# SIGKILL (9) cannot be caught or ignored, so the program gets no chance to clean up.
pkill -KILL -x stubborn

pkill -STOP -x gamma
ps -o pid,stat,args -C gamma

# nohup makes the program ignore SIGHUP. In an interactive shell, `disown -h` does so afterwards.
nohup /usr/local/bin/longjob >~/longjob.log 2>&1 &

# -d starts the session detached. From inside a session, detach with Ctrl-b d.
tmux new-session -d -s exam
tmux ls
sleep 1
