---
machines: debian
---
# Share a directory with a team

Objective 104.5

The users `anna` and `ben` are in the group `dev`.

1. Create `/srv/team` for them:
   - members of `dev` can create files there; other users cannot even look inside
   - new files in it belong to the group `dev`, whoever creates them
   - members can delete only their own files
2. Give the file `/srv/plan.txt` to `anna` and the group `dev`. The owner can read and write it, the group can read it, others have no access.
3. Set the SUID bit on `/usr/local/bin/show-id`, and leave its other permissions as they are.
4. New files that `student` creates after the next login must have the mode 640, and new directories 750.

Useful: `chmod`, `chown`, `chgrp`, `umask`, `stat -c '%A %a %U %G'`
