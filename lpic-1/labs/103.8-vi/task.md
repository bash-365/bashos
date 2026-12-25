---
machines: debian
---
# Edit a file with vi

Objective 103.8

Open `~/letter.txt` with `vi`, and do everything in it without leaving the editor:

1. Delete the line that begins with `DELETE`.
2. Copy the first line to the end of the file.
3. Replace every `colour` by `color`.
4. Below the line `Dear reader,` add the line `Welcome back.`
5. Save, and quit.

Then make `vi` the editor that programs such as `crontab -e` start for you, in every new login.

Useful: `dd`, `yy`, `p`, `G`, `gg`, `o`, `:%s/old/new/g`, `ZZ`, `:wq`. Stuck? `Esc`, then `:q!`
