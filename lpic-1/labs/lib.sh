# Sent ahead of every lab script. shellcheck shell=bash
S=/home/student
KEEP=/var/lib/lpic1 # what a setup needs to remember, such as files to put back
LAB_FAILED=0

# ok <what> <expression>: evaluates the expression, says whether it held, and remembers a failure.
ok() {
  if (eval "$2") >/dev/null 2>&1; then
    printf '  ok       %s\n' "$1"
  else
    printf '  missing  %s\n' "$1"
    LAB_FAILED=1
  fi
}
finish() { exit "$LAB_FAILED"; }

# as_student <command>: runs it in a new login shell of student, as after a fresh login.
as_student() { su -l student -c "$1"; }

# blank_answers <key...>: gives student an answers file with the keys to fill in.
blank_answers() {
  printf '%s = \n' "$@" >"$S/answers"
  chown student: "$S/answers"
}
# answer <key>: what student filled in, without spaces around it.
answer() { sed -n "s/^[[:space:]]*$1[[:space:]]*=[[:space:]]*//p" "$S/answers" | tail -n 1 | sed 's/[[:space:]]*$//'; }

# original <file...>: puts back the files as they were before any lab changed them.
original() {
  local file
  for file; do
    mkdir -p "$KEEP$(dirname "$file")"
    [ -e "$KEEP$file" ] || cp -a "$file" "$KEEP$file"
    # Written in place, because a container cannot replace every file in /etc.
    cat "$KEEP$file" >"$file"
  done
}

# fresh_disks: on the VM, frees and wipes the two spare disks and the USB stick.
fresh_disks() {
  local disk part
  systemctl stop srv-projects.mount srv-archive.mount media-stick.mount 2>/dev/null || true
  original /etc/fstab
  systemctl daemon-reload
  for disk in /dev/vdb /dev/vdc /dev/sda; do
    for part in $(lsblk -nrpo NAME "$disk" | tac); do
      swapoff "$part" 2>/dev/null || true
      umount -A "$part" 2>/dev/null || true
    done
  done
  vgs --noheadings -o vg_name 2>/dev/null | xargs -r -n 1 vgremove -qqff -y >/dev/null
  for disk in /dev/vdb /dev/vdc /dev/sda; do
    # udev reads a disk that was written to, and the kernel refuses a new table while it does.
    # With the lock, udev waits until both are done.
    # shellcheck disable=SC2016 # the inner shell expands these
    udevadm lock --device="$disk" bash -ec '
      for part in $(lsblk -nrpo NAME "$1" | tac); do wipefs -qaf "$part"; done
      blockdev --rereadpt "$1"' - "$disk"
  done
  udevadm settle
}
