---
machines: debian
---
# Redirect mail and look after the queue

Objective 108.3

Postfix runs on this machine and delivers local mail.

1. Mail for `webmaster`, which is not a user, must reach `student`. Use an alias of the system.
2. Mail for the user `leo` must be forwarded to `student`. Set this up in `leo`'s home directory, not as an alias.
3. A message is stuck in the mail queue. In `~/answers`, fill in `stuck_recipient`: the address it cannot reach.
4. Delete that message from the queue.

Send test messages with `echo text | mail -s subject webmaster`, and read them with `mail`.

Useful: `/etc/aliases`, `newaliases`, `~/.forward`, `mailq`, `postsuper -d` (only in Postfix)
