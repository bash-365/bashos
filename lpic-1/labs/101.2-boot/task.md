---
machines: vm
---
# Read what happened during the boot

Objective 101.2

1. Fill in `~/answers`:
   - `firmware`: did this machine boot with `BIOS` or `UEFI`?
   - `init`: the name of the program that runs as process 1
   - `failed_unit`: the service that failed to start
   - `missing_file`: the file whose absence made it fail
2. Save the options that the boot loader gave the kernel in `~/cmdline.txt`.
3. Save this boot's kernel messages of priority warning and worse, from the journal, in `~/warnings.txt`.
4. Create the missing file (its content does not matter) and get the service running.

Useful: `/proc/cmdline`, `/sys/firmware`, `dmesg`, `journalctl`, `systemctl --failed`

When you are done, watch a whole boot: run `sudo reboot`, then `./lab console` in another terminal.
