---
machines: debian
---
# Search and change text with regular expressions

Objective 103.7

1. Save in `~/active.conf` the lines of `~/server.conf` that are neither empty nor comments. A comment may have spaces before its `#`.
2. Save in `~/addresses.txt` every IPv4 address in `~/mixed.txt`: only the address, one per line, sorted, without repeats. All numbers with four parts there are addresses.
3. Save in `~/words.txt` the lines of `~/words.list` that begin with a vowel and end in `ing`, whether they are written in capitals or not.
4. In `~/answers`, fill in `literal`: how many lines of `~/mixed.txt` contain the exact text `a.b*c`.
5. Change `~/server.conf` itself with `sed`: replace `http://` by `https://` everywhere, and `8080` by `8443`, but the port only in the line that begins with `listen`.

Useful: `grep -E`, `-v`, `-o`, `-i`, `-F`, `-c`, `sed -i`, regex(7)
