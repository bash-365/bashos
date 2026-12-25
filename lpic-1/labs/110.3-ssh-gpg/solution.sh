ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519

# ssh-copy-id adds the public key to ~/.ssh/authorized_keys over there. You would type the
# password; here a small program answers for you.
printf '#!/bin/sh\necho lpic1\n' >~/.ssh/askpass
chmod 700 ~/.ssh/askpass
SSH_ASKPASS=~/.ssh/askpass SSH_ASKPASS_REQUIRE=force \
  ssh-copy-id -o StrictHostKeyChecking=accept-new student@rocky

cat >~/.ssh/config <<'END'
Host r
    HostName rocky
    User student
END
ssh r hostname

# -L local port:target:port. -N runs no command, and -f goes to the background after the login.
ssh -f -N -L 8022:localhost:22 r >/dev/null 2>&1

gpg --batch --passphrase '' --quick-generate-key 'Student <student@lpic1.test>' default default never
gpg --armor --export student@lpic1.test >~/student.asc

gpg --output ~/secret.txt.gpg --encrypt --recipient student@lpic1.test ~/secret.txt
gpg --output ~/secret.txt.sig --detach-sign ~/secret.txt
gpg --verify ~/secret.txt.sig ~/secret.txt

# GnuPG made a certificate for revoking the key at the same time:
ls ~/.gnupg/openpgp-revocs.d
