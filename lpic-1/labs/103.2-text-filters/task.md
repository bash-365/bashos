---
machines: debian
---
# Get answers out of a web server's log

Objective 103.2

Work on `~/logs/access.log`. In each line, the first field is the client's address and the last but one is the status code. Save:

1. in `~/top3.txt`: the three addresses with the most requests, the busiest first, each with its number of requests in front
2. in `~/part.txt`: lines 101 to 110
3. in `~/departments.txt`: the second column of `~/people.csv`, sorted, without repeats and without the header line
4. in `~/shout.txt`: the text of `~/people.csv` in capital letters

Then:

5. In `~/answers`, fill in `old_errors`: how many lines of the compressed `~/logs/old.log.xz` have the status code 404. Do not unpack the file on the disk.
6. Split `access.log` into pieces of 100 lines: `~/pieces/part-aa`, `part-ab` and so on.
7. Write the SHA-256 checksum of `~/logs/access.log` to `~/SHA256SUMS`, in the format that `sha256sum -c` reads.

Useful: `cut`, `sort`, `uniq`, `head`, `tail`, `sed`, `tr`, `xzcat`, `wc`, `split`
