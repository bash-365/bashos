renice -n 10 -p "$(pgrep -x crunch)"

# Only root may lower a nice value, which raises the priority.
sudo renice -n -5 -p "$(pgrep -x important)"

nohup nice -n 15 /usr/local/bin/indexer >/dev/null 2>&1 &

# nice without a command prints the nice value of the shell.
echo "default_nice = $(nice)" >~/answers
sleep 0.5
ps -eo pid,ni,comm | grep -E 'crunch|important|indexer'
