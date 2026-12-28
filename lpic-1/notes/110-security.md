# Topic 110: Security

> Exam 102, 10 questions: audit a system, secure a host, and protect data with SSH and GnuPG.

## 110.1 Perform security administration tasks

Weight 3 · [Lab 110.1: security audit](../labs/110.1-security-audit/task.md) · start with `./lab start 110.1`

**SUID and SGID programs** run with the rights of their owner or group, so you should know them all:

```bash
find / -xdev -type f -perm -4000 -ls        # SUID; -2000 SGID; /6000 either
```

**Passwords**

```bash
passwd -l lena               # lock the password, like usermod -L; -u unlocks
passwd -e lena               # it must be changed at the next login
chage -M 90 -W 7 lena        # and every 90 days, with a warning 7 days before
chage -l lena                # show all this
usermod -e 2030-12-31 lena   # the account itself ends on this day
```

**Open ports and files**

| Command | What it shows |
| --- | --- |
| `ss -tulnp`, `netstat -tulnp` | Ports with the programs that opened them, from inside |
| `nmap host`, `nmap -p 1-65535 host`, `nmap -sU host` | Open ports, from outside. Scan only machines that are yours, or with permission |
| `lsof -i :80`, `lsof -u lena`, `lsof /mnt` | Open files and connections: by port, user, filesystem |
| `fuser -v 80/tcp`, `fuser -vm /mnt` | Processes that use a port or a filesystem. `-k` kills them |

**Limits:** `ulimit -a` shows those of the shell: `-u` processes, `-n` open files, `-f` size of files, `-v` memory, `-t` seconds of processor time. `-S` is the soft limit, and `-H` the hard one, which only root can raise. Permanent ones are in `/etc/security/limits.conf` and `/etc/security/limits.d/`:

```
lena    hard  nproc      50        # at most 50 processes
@staff  soft  nofile     2048
*       hard  maxlogins  4
```

**Who is here?** `who` lists the logged-in users, `w` adds what they are doing and the load, `last` shows past logins from `/var/log/wtmp` (`wtmp.db` on Debian 13), `lastb` failed ones, and `lastlog` the last login of every user.

**Becoming somebody else**

- `su - lena` starts a login shell, with the environment of lena, and asks for the password of **lena**. `su` without `-` keeps the present environment.
- `sudo cmd` asks for **your own** password, and writes to the log. `sudo -i` gives a root shell, `sudo -u lena cmd` uses another account, and `sudo -l` lists what you may do.

`/etc/sudoers`, and files in `/etc/sudoers.d/`, are edited with `visudo`, which checks the syntax:

```
# who    host=(as whom)    what
lena     ALL=(ALL:ALL)     ALL
%ops     ALL=(root)        NOPASSWD: /usr/bin/systemctl restart nginx
```

`visudo -f /etc/sudoers.d/ops` edits one file there. A script writes a temporary file, checks it, and only then installs it:

```bash
tmp=$(mktemp)
echo '%ops ALL=(root) NOPASSWD: /usr/bin/systemctl restart nginx' > "$tmp"
sudo visudo -cf "$tmp"       # refuse a file with a syntax error
sudo install -m 440 "$tmp" /etc/sudoers.d/ops
rm -f "$tmp"
```

!!! warning "A bad sudoers file can lock out `sudo`"
    Check the temporary file with `visudo -cf` before it lands in `/etc/sudoers.d/`. Keep a root shell open until `sudo -l` still works.

## 110.2 Setup host security

Weight 3 · [Lab 110.2: host security](../labs/110.2-host-security/task.md) · start with `./lab start 110.2`

**Shadow passwords:** `/etc/passwd` must be readable for all, so the hashes are in `/etc/shadow`, which is not. `pwconv` moves them there, and `pwunconv` back.

**Switch off what nobody needs**

| System | How |
| --- | --- |
| systemd | `systemctl disable --now telnet.socket`; `systemctl mask` to prevent any start |
| SysVinit | `update-rc.d NAME disable`, `chkconfig NAME off`. The scripts are in `/etc/init.d/`, and `/etc/inittab` sets the runlevel |
| xinetd | `disable = yes` in the service's file in `/etc/xinetd.d/`. The general settings are in `/etc/xinetd.conf` |

xinetd listened on many ports, and started a service only when somebody connected. Today systemd does this with socket units: the manual page is systemd.socket(5), `systemctl list-sockets` shows them, and disabling only the service is not enough, because its socket starts it again.

**TCP wrappers** (libwrap) check a client's address before a service sees it. Only programs that use the library obey them.

1. A match in `/etc/hosts.allow`: allowed.
2. Otherwise, a match in `/etc/hosts.deny`: refused.
3. No match at all: allowed.

```
/etc/hosts.allow    sshd: 10.0.0.0/255.0.0.0, .example.org
/etc/hosts.deny     ALL: ALL
```

**`/etc/nologin`:** while this file exists, only root can log in, and others see its text. To block a single account, use the shell `/usr/sbin/nologin`.

## 110.3 Securing data with encryption

Weight 4 · [Lab 110.3: SSH and GPG](../labs/110.3-ssh-gpg/task.md) · start with `./lab start 110.3`

**OpenSSH: the files**

| File | Content |
| --- | --- |
| `~/.ssh/id_rsa`, `~/.ssh/id_ecdsa`, `~/.ssh/id_ed25519` | Your **private** keys: mode 600, never leave the machine |
| `id_rsa.pub`, `id_ecdsa.pub`, `id_ed25519.pub` | The public keys that belong to them |
| `~/.ssh/id_dsa`, `id_dsa.pub` | DSA: obsolete, and no longer supported |
| `~/.ssh/authorized_keys` | On the server: the public keys that may log in to this account |
| `~/.ssh/known_hosts`, `/etc/ssh/ssh_known_hosts` | On the client: the host keys of servers, for you and for all users |
| `~/.ssh/config`, `/etc/ssh/ssh_config` | Settings of the client |
| `/etc/ssh/sshd_config` | Settings of the server: `PermitRootLogin`, `PasswordAuthentication`, `AllowUsers`, `X11Forwarding` |

The server has host keys to prove who it is, each with a private and a public part:

- `/etc/ssh/ssh_host_rsa_key` and `ssh_host_rsa_key.pub`
- `/etc/ssh/ssh_host_dsa_key` and `ssh_host_dsa_key.pub` (obsolete)
- `/etc/ssh/ssh_host_ecdsa_key` and `ssh_host_ecdsa_key.pub`
- `/etc/ssh/ssh_host_ed25519_key` and `ssh_host_ed25519_key.pub`

If a host key has changed, ssh warns you: the server was installed again, or somebody is in between. `ssh-keygen -R host` removes the old key.

**Using it**

```bash
ssh-keygen -t ed25519                     # create a pair; -p changes the passphrase
ssh-keygen -lf key.pub                    # fingerprint
ssh-copy-id lena@server                   # add your public key to authorized_keys over there
eval "$(ssh-agent)"; ssh-add              # type the passphrase once; ssh-add -l lists, -D forgets
ssh lena@server uptime                    # run one command
scp file server:/tmp/; sftp server        # copy files

ssh -L 8080:db:80 gate                    # port 8080 here leads to db:80, seen from gate
ssh -R 9000:localhost:80 gate             # port 9000 on gate leads to port 80 here
ssh -X server                             # X11 programs from there on the screen here
ssh -f -N -L ...                          # in the background, without a command
```

With this in `~/.ssh/config`, `ssh web` is short for `ssh lena@server.example.org`:

```
Host web
    HostName server.example.org
    User lena
```

**GnuPG:** everything is in `~/.gnupg/`. `gpg-agent` remembers passphrases, and can also take the place of ssh-agent.

| Task | Command |
| --- | --- |
| Create a key | `gpg --full-generate-key`, or `--gen-key` with fewer questions. In a script: `gpg --batch --passphrase '' --quick-generate-key lena@example.org` |
| List keys | `gpg --list-keys`, `gpg --list-secret-keys` |
| Export and import | `gpg --export --armor lena > lena.asc`, `gpg --import lena.asc` |
| Encrypt for somebody | `gpg --encrypt --recipient lena file` writes `file.gpg`, with **their public** key |
| Encrypt with a password | `gpg --symmetric file` |
| Decrypt | `gpg --decrypt file.gpg`: uses **your private** key |
| Sign | `gpg --sign file`, `--clearsign` for text, `--detach-sign` into `file.sig` |
| Verify | `gpg --verify file.sig file`: uses the signer's public key |
| Trust a key | `gpg --edit-key lena`, then `sign` and `trust` |
| Key servers | `gpg --keyserver URL --send-keys ID`, `--recv-keys`, `--search-keys` |

**Revocation:** if the private key is lost or stolen, a revocation certificate tells others to stop using it. Create it early, with `gpg --output revoke.asc --gen-revoke lena`, and keep it in a safe place. Current versions put one into `~/.gnupg/openpgp-revocs.d/` for each new key. To use it, import it, and send the key to the key servers again.
