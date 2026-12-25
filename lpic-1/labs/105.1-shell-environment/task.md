---
machines: debian
---
# Set up the shell for yourself and for others

Objective 105.1

1. Add `/opt/tools/bin` to the command search path of every user, for every login. Do not edit files in home directories for this.
2. For `student` only, in interactive shells:
   - an alias `ll` for `ls -l`
   - a function `mkcd` that creates the directory in its first argument, with its parents if needed, and changes into it
3. For `student` only: set the environment variable `PAGER` to `less` at login, so that programs see it.
4. Every user account that is created from now on must start with a directory `bin` and a file `WELCOME.txt` in the home directory.

Useful: `/etc/profile`, `/etc/profile.d/`, `/etc/skel/`, `~/.profile`, `~/.bashrc`, the section INVOCATION in bash(1)
