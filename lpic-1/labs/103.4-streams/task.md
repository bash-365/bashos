---
machines: debian
---
# Send output where you want it

Objective 103.4

The program `report` writes to standard output and to standard error.

1. Run it so that its standard output lands in `~/out.txt` and its standard error in `~/err.txt`.
2. Run it so that both land in `~/both.txt`, in the order in which they were written.
3. Run it so that its standard output is added to the end of `~/history.txt` and still appears on the screen. Do not lose what the file already holds.
4. `~/names.txt` holds file names, one per line. Create an empty file with each name in `~/made`, with one `xargs` command. Some names have spaces.

Useful: `>`, `>>`, `2>`, `2>&1`, `tee`, `xargs`
