# Topic 103: GNU and Unix Commands

> Exam 101, 26 questions, the largest topic of both exams: the command line itself, from pipes, filters and regular expressions to processes and vi.

## 103.1 Work on the command line

Weight 4 · [Lab 103.1: command line](../labs/103.1-command-line/task.md) · start with `./lab start 103.1`

`bash` looks for a command as an alias, a function, a builtin, and then a program in the directories of `PATH`. A program outside of the PATH needs its path: `./script`, `/opt/app/run`.

| Command | What it does |
| --- | --- |
| `type NAME` | Says what the shell would run, `type -t` in one word: `alias`, `keyword`, `function`, `builtin` or `file`. `which NAME` searches only the PATH |
| `echo`, `pwd` | Print text, and the current directory |
| `uname -a` | Prints the kernel's name, version and architecture. `-r` is only the release |
| `man 5 passwd` | Shows the page from section 5. `man -k word` (`apropos`) searches |
| `NAME=value` | Sets a shell variable: no spaces around `=` |
| `export NAME` | Hands it on to programs |
| `env` | Lists the environment; `env NAME=x cmd` runs a command with a changed one |
| `set` | Lists all variables and functions, and changes options: `set -x` shows each command, `set -o noclobber` protects files from `>` |
| `unset NAME` | Removes a variable or a function |

The sections of the manual: 1 commands, 2 system calls, 3 library functions, 4 devices, 5 file formats, 6 games, 7 various, 8 administration.

**Quoting**

| Written as | Result |
| --- | --- |
| `'text'` | Exactly this text |
| `"text"` | `$`, `` ` ``, `\` and `!` keep their meaning; spaces and `*` do not |
| `\x` | Exactly the character x |
| `$(cmd)`, `` `cmd` `` | The output of cmd |

The names of files need quotes too:

```bash
rm 'what?'               # this one file; rm what? also deletes what1
touch 'cost $1.txt'      # in "cost $1.txt" and cost\ $1.txt, the shell replaces $1
```

**Sequences:** `a; b` runs both, `a && b` runs b only if a succeeded, `a || b` only if it failed.

**History:** `history` lists it, `!!` repeats the last command, `!42` number 42, `!ssh` the last one that begins with ssh. Ctrl+R searches. The file is `~/.bash_history`, written when the shell ends; `HISTFILE`, `HISTSIZE` and `HISTFILESIZE` control it.

## 103.2 Process text streams using filters

Weight 2 · [Lab 103.2: text filters](../labs/103.2-text-filters/task.md) · start with `./lab start 103.2`

| Command | What it does |
| --- | --- |
| `cat` | Joins files. `-n` numbers the lines, `-A` shows invisible characters |
| `less` | Shows page by page. `/word` searches, `q` quits |
| `head`, `tail` | First or last 10 lines. `-n 20`, `-c 100` for bytes, `tail -n +5` from line 5 on, `tail -f` follows |
| `nl` | Numbers the lines, by default only those that are not empty. `-ba` all |
| `wc` | Counts lines, words and bytes: `-l`, `-w`, `-c`; `-m` characters |
| `cut` | Cuts out columns: `-d : -f 1,3`, `-c 1-8` |
| `paste` | Joins files side by side. `-d ,` sets the separator, `-s` turns lines into one row |
| `sort` | Sorts. `-n` as numbers, `-r` reversed, `-k 2` by the second field, `-t :` separator, `-u` without repeats |
| `uniq` | Joins equal neighbours: sort first. `-c` counts, `-d` only repeated ones, `-u` only single ones |
| `tr` | Replaces or deletes characters: `tr a-z A-Z`, `tr -d '\r'`, `tr -s ' '`. Reads only standard input |
| `sed` | Edits a stream: see 103.7 |
| `split` | Cuts a file into pieces: `-l 100` lines, `-b 10M` bytes. They are called xaa, xab ... |
| `od` | Shows bytes: octal, `-t x1` or `-x` hexadecimal, `-c` characters |
| `zcat`, `bzcat`, `xzcat` | `cat` for files compressed with gzip, bzip2 and xz |
| `md5sum`, `sha256sum`, `sha512sum` | Print checksums. `-c FILE` compares |

A pipeline is several of these filters in a row. Count the login shells in `/etc/passwd`:

```bash
cut -d: -f7 /etc/passwd | sort | uniq -c | sort -rn
#      18 /usr/sbin/nologin
#       3 /bin/bash
#       1 /bin/sync
```

`cut` keeps the last field, `sort` puts equal lines together, `uniq -c` counts each run, and `sort -rn` puts the largest count first.

The same shape answers a log: which addresses hit a 404, busiest first.

```bash
grep ' 404 ' access.log | cut -d' ' -f1 | sort | uniq -c | sort -rn | head
#     12 192.0.2.10
#      4 198.51.100.7
```

## 103.3 Perform basic file management

Weight 4 · [Lab 103.3: files](../labs/103.3-files/task.md) · start with `./lab start 103.3`

| Command | Options worth knowing |
| --- | --- |
| `ls` | `-l` long, `-a` hidden files, `-d` the directory itself, `-h` readable sizes, `-t` by time, `-R` recursive, `-i` inodes |
| `cp` | `-r` recursive, `-p` keep mode, owner and times, `-a` everything, `-i` ask, `-u` only newer. Only root can keep another user's owner; as anyone else the copy belongs to you |
| `mv` | Moves and renames. `-i` ask, `-n` never overwrite |
| `rm` | `-r` recursive, `-f` without asking. `rmdir` removes only empty directories |
| `mkdir` | `-p` with parents, `-m 750` with this mode |
| `touch` | Creates a file, or sets its times: `-d '2 days ago'`, `-t 202601311200` |
| `file` | Says what kind of file it is, from its content |

**File globbing** is done by the shell, before the command runs: `*` any text, `?` one character, `[abc]`, `[a-z]`, `[!0-9]` one character from the set, or not from it. `{a,b}` is brace expansion, which does not look at files at all. A leading dot must be typed.

**find** searches a tree by its properties:

```bash
find /home -name '*.jpg' -size +5M          # + more than, - less than; c k M G
find /var/log -type f -mtime +30            # changed more than 30 days ago; -mmin for minutes
find / -user lena -perm -4000               # by owner, by permissions
find . -name '*.tmp' -delete
find . -type f -exec chmod 640 {} \;        # one command per file; + instead of \; groups them
```

!!! warning "Look before you delete"
    `find . -name '*.tmp' -delete` removes every match under the current directory, with no list and no undo. Run the same `find` without `-delete` first, and check that `.` is the tree you mean.

**Archives and compression**

```bash
tar -cvf a.tar dir        # create; z gzip, j bzip2, J xz: tar -czf a.tar.gz dir
tar -tf a.tar             # list
tar -xf a.tar -C /target  # extract; tar recognises the compression itself
find dir | cpio -o > a.cpio      # cpio takes the names from standard input
cpio -id -D /target < a.cpio     # extract, and create directories; without -D into the current one
dd if=/dev/sda of=disk.img bs=4M status=progress
dd if=/dev/zero of=empty.img bs=1M count=64      # 64 blocks of 1 MiB
```

!!! warning "`dd` writes the disk you name"
    `dd if=/dev/sda of=disk.img` copies a whole disk. Swap `if` and `of` and it overwrites that disk. Confirm the device with `lsblk` first, and never aim `of=` at a disk that holds data you need.

`gzip`, `bzip2` and `xz` replace a file by its compressed version (`.gz`, `.bz2`, `.xz`), and `-k` keeps the original. `gunzip`, `bunzip2` and `unxz` go back, as does `-d`. xz makes the smallest files, gzip is the fastest.

## 103.4 Use streams, pipes and redirects

Weight 4 · [Lab 103.4: streams](../labs/103.4-streams/task.md) · start with `./lab start 103.4`

Each process starts with three streams: 0 standard input, 1 standard output, 2 standard error.

| Written as | Meaning |
| --- | --- |
| `> file`, `>> file` | Output replaces the file, or is added to it |
| `2> file`, `2>> file` | The same for errors |
| `> file 2>&1`, `&> file` | Both into the file. In the first form the order matters: see the example below |
| `2>/dev/null` | Throw errors away |
| `< file` | Input from the file |
| `<< END` | Here document: the following lines are the input, up to `END` |
| `<<< "text"` | Here string |
| `a \| b` | The output of a is the input of b. `a \|& b` takes the errors too |

Redirections are applied from left to right. A command that writes `out` to standard output and `err` to standard error:

```bash
{ echo out; echo err >&2; } > both.txt 2>&1
cat both.txt
# out
# err

{ echo out; echo err >&2; } 2>&1 > out.txt
# err          (still on the terminal)
cat out.txt
# out
```

`> both.txt 2>&1` first sends standard output to the file, then points standard error at the same place. `2>&1 > out.txt` first points standard error at the terminal (where standard output still is), then sends standard output to the file, so `err` never reaches `out.txt`.

`tee` writes its input to a file and passes it on: `make | tee build.log`, with `-a` to append. It also helps with sudo: `echo x | sudo tee /etc/file`.

`xargs` turns its input into arguments: `cat names | xargs mkdir`. `-n 1` takes one at a time, `-I {}` puts them in place. Names with spaces break `ls *.txt | xargs ...`, so ask `find` for names that end with a null byte:

```bash
find . -maxdepth 1 -name '*.txt' -print0 | xargs -0 -I {} mv {} {}.old
```

## 103.5 Create, monitor and kill processes

Weight 4 · [Lab 103.5: processes](../labs/103.5-processes/task.md) · start with `./lab start 103.5`

**Jobs** belong to a shell. `cmd &` starts one in the background, Ctrl+Z stops the current one, `jobs` lists them, `fg %1` and `bg %1` continue number 1 in front or behind. `nohup cmd &` survives a logout and writes to `nohup.out`; `disown -h %1` does so for a job that already runs.

**Looking**

| Command | What it shows |
| --- | --- |
| `ps aux`, `ps -ef` | All processes. `ps -u lena`, `ps -C sshd`, `ps -eo pid,ni,comm` |
| `top` | A live list. `P` sorts by CPU, `M` by memory, `k` kills, `r` changes the nice value, `q` quits |
| `pgrep -a ssh` | Process IDs by name. `-u` by user |
| `pstree` | Processes as a tree |
| `uptime` | Running time, users, and the load of the last 1, 5 and 15 minutes |
| `free -h` | Memory and swap. Look at `available`, not at `free` |
| `watch -n 5 df` | Runs a command again every 5 seconds (2 by default) |

States in ps: R running, S sleeping, D waiting for a device, T stopped, Z zombie: ended, but its parent has not asked for the result.

**Signals:** `kill 1234`, `kill -9 1234`, `kill -HUP 1234`, `killall httpd`, `pkill -u lena`. `kill -l` lists them.

| Number | Name | Meaning |
| --- | --- | --- |
| 1 | SIGHUP | The terminal closed; many daemons read their configuration again |
| 2 | SIGINT | Ctrl+C |
| 9 | SIGKILL | Ends at once, and cannot be caught |
| 15 | SIGTERM | Please end. The default |
| 18, 19, 20 | SIGCONT, SIGSTOP, SIGTSTP | Continue, stop, Ctrl+Z |

**Terminals that stay:** in `screen`, the prefix is Ctrl+A: `c` new window, `n` next, `d` detach; `screen -ls` and `screen -r` list and return. In `tmux`, it is Ctrl+B with the same three keys, `%` and `"` split the window, and `tmux ls` and `tmux attach -t NAME` list and return.

## 103.6 Modify process execution priorities

Weight 2 · [Lab 103.6: priorities](../labs/103.6-priorities/task.md) · start with `./lab start 103.6`

The nice value goes from **-20** (gets the most time) to **19** (gives way to all others). The default is **0**. Only root may lower it.

```bash
nice -n 15 tar -czf home.tgz /home     # start with 15; nice without a number adds 10
renice -n 5 -p 1234                    # change a running process; -u lena, -g GROUP
ps -eo pid,ni,pri,comm                 # NI is the nice value
top                                    # columns NI and PR (PR is 20 + NI); r changes it
```

**Easy to mix up:** a high nice value is a low priority.

## 103.7 Search text files using regular expressions

Weight 3 · [Lab 103.7: regular expressions](../labs/103.7-regular-expressions/task.md) · start with `./lab start 103.7`

| Element | Matches |
| --- | --- |
| `.` | Any one character |
| `[abc]`, `[a-z]`, `[^0-9]` | One of these, a range, or anything but these |
| `[[:digit:]]`, `[[:space:]]`, `[[:upper:]]` | Classes |
| `^`, `$` | The beginning and the end of the line |
| `*` | The element before it, any number of times, also zero |
| `+`, `?` | Once or more; once or not at all (extended) |
| `{2,5}` | Two to five times (extended) |
| `(ab\|cd)` | Either, as a group (extended) |
| `\1` | The same text that the first group matched |

In **basic** expressions (`grep`, `sed`), the extended elements need a backslash: `\+`, `\?`, `\{2\}`, `\(\)`, `\|`. In **extended** ones (`grep -E`, `egrep`, `sed -E`), they do not. `fgrep`, or `grep -F`, knows no special characters at all. The manual page is regex(7).

A regular expression is not a glob: `*.txt` as a glob is `.*\.txt$` as a regular expression.

`grep`: `-i` ignore case, `-v` lines that do not match, `-c` count, `-n` line numbers, `-l` only file names, `-o` only the match, `-r` recursive, `-w` whole words, `-A 2`, `-B 2`, `-C 2` lines around it.

`sed`:

```bash
sed 's/old/new/' f        # the first match in each line; g all of them, i ignores case
sed -i.bak 's/a/b/g' f    # change the file, and keep a copy
sed '/^#/d' f             # delete lines
sed -n '5,10p' f          # print only lines 5 to 10
sed -e '1d' -e '$d' f     # several commands; $ is the last line
sed 's|/usr|/opt|g' f     # another separator
```

## 103.8 Basic file editing

Weight 3 · [Lab 103.8: vi](../labs/103.8-vi/task.md) · start with `./lab start 103.8`

vi starts in **command mode**. `i` leads to **insert mode**, Esc back. A colon opens the **command line**. Most of the exam's questions are about these keys:

| Key | Action |
| --- | --- |
| `h`, `j`, `k`, `l` | Left, down, up, right |
| `0`, `$`, `w`, `b` | Beginning and end of the line; next and previous word |
| `gg`, `G`, `5G` | First line, last line, line 5 |
| `i`, `a` | Insert before, or after, the cursor. `I`, `A`: at the beginning, or end, of the line |
| `o`, `O` | Open a new line below, or above |
| `x`, `dd`, `dw`, `D` | Delete a character, the line, a word, the rest of the line |
| `d`, `y`, `c` | Delete, copy (yank), change: followed by a movement, such as `d$` or `y3w` |
| `yy`, `p`, `P` | Copy the line; put it below, or above |
| `3dd` | A number repeats a command |
| `u`, `.` | Undo; repeat the last change |
| `/text`, `?text` | Search forwards, or backwards. `n` next, `N` previous |
| `:w`, `:w!`, `:w name` | Save; save by force; save as |
| `:q`, `:q!` | Quit; quit without saving |
| `:wq`, `:x`, `ZZ` | Save and quit |
| `:%s/a/b/g` | Replace everywhere |
| `:!cmd`, `:r file` | Run a command; read a file in |

`EDITOR` (and `VISUAL`) names the editor that crontab, visudo and others start: `export EDITOR=vi` in `~/.bash_profile` or `~/.profile`. Debian also has `update-alternatives --config editor`. `vim` is the improved vi; `nano` shows its keys at the bottom of the screen; Emacs is a large, programmable editor that is left with Ctrl+X Ctrl+C.

<div data-search-exclude markdown="1">

This topic elsewhere: the satire [Why uniq lies until you sort](https://lifehacker.dev/hacks/sort-uniq-count-tally/).

</div>
