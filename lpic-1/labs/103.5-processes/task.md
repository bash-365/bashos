---
machines: debian
---
# Control running processes

Objective 103.5

Some processes of yours are running: several named `alpha`, one `stubborn` and one `gamma`.

1. End all `alpha` processes with one command, and with the normal signal.
2. End `stubborn`. It ignores the normal signal.
3. Pause `gamma` without ending it.
4. Start `/usr/local/bin/longjob` in the background, so that it keeps running after you log out. Its output must go to `~/longjob.log`.
5. Start a tmux session with the name `exam`, and detach from it.

Useful: `pgrep`, `pkill`, `killall`, `kill -l`, `nohup`, `tmux`, signal(7)
