---
machines: debian
---
# Write two shell scripts

Objective 105.2

Create two Bash scripts that every user can run.

`/usr/local/bin/countdown N`
- prints the numbers from N down to 1, one per line, and then `Go!`
- without an argument, or if N is not a whole number, prints a message to standard error and ends with the exit status 2

`/usr/local/bin/savedir DIR ARCHIVE`
- packs the directory DIR into the gzip-compressed tar file ARCHIVE, and ends with the status 0
- if DIR is not a directory, sends a mail to `root` with the subject `savedir failed`, and ends with the status 1
- has to cope with spaces in both names

Useful: `test` or `[ ]`, `$#`, `[[ $n =~ ^[0-9]+$ ]]`, `seq`, `while`, `mail -s`, `exit`
