---
machines: debian
---
# Find, copy and archive files

Objective 103.3

1. In `~/project`, delete every file that ends in `.log` and was last changed more than 30 days ago. Keep the newer ones.
2. Save the paths of all files in `~/project` that are larger than 1 MiB in `~/big.txt`, one per line.
3. Copy `~/project` to `~/backup/project`, with its subdirectories, and keep the times and permissions of the files.
4. Pack the directory `~/project/docs` into the xz-compressed archive `~/docs.tar.xz`. The paths in the archive must begin with `docs/`.
5. Unpack the cpio archive `~/incoming.cpio` into `~/incoming`.
6. With `dd`, create `~/disk.img`: exactly 5 MiB of zeros.

Useful: `find`, `cp`, `tar`, `cpio`, `dd`, `stat`
