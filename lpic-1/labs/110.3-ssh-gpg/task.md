---
machines: debian rocky
---
# Use SSH keys, tunnels and GnuPG

Objective 110.3

On the machine `rocky` you are also `student`, with the password `lpic1`.

1. Create an Ed25519 key pair without a passphrase in the usual place, and use it to log in to `rocky` without a password.
2. Make `ssh r` connect to `rocky`, with an entry in your SSH client configuration.
3. Open a tunnel that stays in the background: port 8022 on this machine must lead to port 22 on `rocky`.
4. Create a GnuPG key for `student@lpic1.test`, without a passphrase, and export its public part as text to `~/student.asc`.
5. Encrypt `~/secret.txt` for that key into `~/secret.txt.gpg`.
6. Sign `~/secret.txt` with a detached signature in `~/secret.txt.sig`.

Outside of a lab, protect your keys with a passphrase, and let `ssh-agent` and `gpg-agent` remember it.

Useful: `ssh-keygen`, `ssh-copy-id`, `~/.ssh/config`, `ssh -f -N -L`, `gpg --full-generate-key` or `--quick-generate-key`, `--export`, `--armor`, `--encrypt`, `--detach-sign`
