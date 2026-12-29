# Topic 105: Shells and Shell Scripting

> Exam 102, 8 questions: set up the environment of a shell, and write simple scripts.

## 105.1 Customize and use the shell environment

Weight 4 · [Lab 105.1: shell environment](../labs/105.1-shell-environment/task.md) · start with `./lab start 105.1`

Which files Bash reads depends on how it starts:

| Shell | Reads |
| --- | --- |
| Login: console, ssh, `su -`, `bash -l` | `/etc/profile` (and with it `/etc/profile.d/*.sh`), then the **first** that exists of `~/.bash_profile`, `~/.bash_login`, `~/.profile` |
| Interactive, not login: a new terminal window, `bash` | `/etc/bash.bashrc` (Debian) or `/etc/bashrc` (Red Hat), and `~/.bashrc` |
| Script | None of them; only the file named in `BASH_ENV` |
| At the end of a login shell | `~/.bash_logout` |

Most distributions read `~/.bashrc` from the login files as well. For all users, change `/etc/profile.d/` rather than `/etc/profile`, which belongs to a package.

`source file`, or `. file`, runs a file in the **current** shell. After a change to `~/.bashrc`, that makes it take effect without a new login.

```bash
PATH="$PATH:/opt/tools/bin"      # add a directory to the search path
export EDITOR=vi                 # for this shell and the programs it starts
unset EDITOR                     # remove a variable
env                              # the environment; set shows shell variables and functions too
alias ll='ls -l'                 # alias alone lists them, unalias ll removes one, \ls avoids it
```

A function takes arguments, which an alias cannot:

```bash
mkcd() { mkdir -p -- "$1" && cd -- "$1"; }      # or: function mkcd { ...; }
declare -f mkcd                                 # show it; export -f hands it to child shells
```

New users start with a copy of `/etc/skel`. Bash's prompt is in `PS1`.

## 105.2 Customize or write simple scripts

Weight 4 · [Lab 105.2: scripts](../labs/105.2-scripts/task.md) · start with `./lab start 105.2`

The first line, `#!/bin/bash`, chooses the interpreter (the shebang). The script needs read and execute permission. You can always run it as `./script` or `bash script`. A place in the PATH, such as `/usr/local/bin`, is only needed to run it by its bare name. Linux ignores the SUID bit on scripts.

| Variable | Content |
| --- | --- |
| `$0`, `$1` ... `$9`, `${10}` | Name of the script, arguments |
| `$#`, `$@`, `$*` | Number of arguments; all of them. `"$@"` keeps each one in one piece |
| `$?` | Exit status of the last command: 0 is success |
| `$$`, `$!` | Process ID of the shell, and of the last background job |

`test EXPR` and `[ EXPR ]` are the same. The spaces inside the brackets are necessary.

| Test | True if |
| --- | --- |
| `-e`, `-f`, `-d`, `-L` | It exists; is a regular file; a directory; a symbolic link |
| `-r`, `-w`, `-x`, `-s` | It can be read, written, executed; is not empty |
| `-z "$a"`, `-n "$a"` | The text is empty; is not empty |
| `"$a" = "$b"`, `!=` | Texts are equal; differ |
| `"$a" -eq "$b"`, `-ne`, `-lt`, `-le`, `-gt`, `-ge` | Numbers: equal, not equal, less, less or equal, greater, greater or equal |
| `! A`, `A -a B`, `A -o B` | Not, and, or. Better: `[ A ] && [ B ]` |

```bash
#!/bin/bash
if [ $# -eq 0 ]; then
  echo "Usage: $0 file..." >&2
  exit 1
elif [ "$1" = all ]; then
  set -- *                      # replace the arguments
fi

for file in "$@"; do
  [ -f "$file" ] || continue
  lines=$(wc -l < "$file")      # command substitution
  echo "$file: $lines"
done

for i in $(seq 1 2 9); do echo "$i"; done      # 1 3 5 7 9

while read -r user rest; do     # read splits a line into variables
  echo "$user"
done < list.txt

n=3
until [ "$n" -eq 0 ]; do n=$((n - 1)); done

case "$1" in
  start|stop) echo "$1" ;;
  *) echo 'unknown' ;;
esac
```

`a && b` runs b if a succeeded, and `a || b` if it failed. `exit 3` ends the script with that status. `exec cmd` replaces the shell by cmd; `exec > log` redirects all further output.

Mail for the superuser: `df -h | mail -s 'Disk space' root`, for example only if a test finds something wrong.

`bash -n script` checks the syntax, and `bash -x script` shows each command as it runs.

<div data-search-exclude markdown="1">

This topic elsewhere: the satire [Make Bash fail loudly](https://lifehacker.dev/hacks/bash-strict-mode-fail-loudly/).

</div>
