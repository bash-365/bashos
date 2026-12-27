---
machines: rocky
internet: yes
---
# Manage packages with RPM and DNF

Objective 102.5

On this machine `yum` is another name for `dnf`, and both take the same commands. The exam says `yum`.

1. Install the package `tree`.
2. In `~/answers`, fill in:
   - `ps_package`: the name of the package (without its version) that owns `/usr/bin/ps`
   - `sshd_unit`: the full path of the file `sshd.service`, which belongs to the package `openssh-server`
3. `~/rpms` holds the package file of `zip`. Unpack its files into `~/unpacked` without installing it.
4. A file of the package `lsof` has the wrong permissions. Find it, and restore what the package says.
5. Define a repository in `/etc/yum.repos.d/lab.repo` with the ID `lab`, the name `Lab packages`, the URL `file:///srv/repo` and signature checking on. It must be disabled.

Useful: `yum`, `rpm -qf`, `-ql`, `-V`, `--setperms`, `rpm2cpio`, `cpio`
