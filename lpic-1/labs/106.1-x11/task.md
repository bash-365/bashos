---
machines: debian
---
# Configure X11 without a screen

Objective 106.1

This machine has no display, but the files and variables are the same.

1. Create the file `/etc/X11/xorg.conf.d/00-keyboard.conf`. It must give every keyboard the German layout (`de`), with an `InputClass` section.
2. In `~/answers`, fill in:
   - `display`: the value of `DISPLAY` that shows a program on the second screen of the first display of the host `rocky`
   - `allow_host`: the complete command that lets programs from the host `rocky` use your X server
   - `error_file`: the file in the home directory where the messages of programs in an X session land, as `~/...`

Useful: xorg.conf(5), X(7) and xhost(1), which are not installed here: read them at https://manpages.debian.org. A display name has the form `host:display.screen`, and both numbers start at 0.
