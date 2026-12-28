# LPIC-1

> Everything to prepare for the LPIC-1 certification (Linux Administrator, version 5.0) in one place: notes for every objective, practice machines to break and repair, labs that check your work, and mock exams.

```bash
git clone https://github.com/bash-365/bashos.git
cd bashos/lpic-1

./lab start 103.7     # set up a lab, and show its task
./lab shell           # work on it in a real Linux machine
./lab check           # find out what is right, and what is missing
./lab exam 101        # 60 questions, 90 minutes, weighted like the real exam
```

**[Study in the browser](https://bash-365.github.io/bashos/lpic-1/)**: the same lessons, questions and mock exams, with search, and what you missed comes back for review. The labs run on your own computer.

## The certification

You need both exams, in any order. There are no prerequisites, and the certification is valid for five years.

| | Exam 101 (101-500) | Exam 102 (102-500) |
| --- | --- | --- |
| Topics | [101 System architecture](notes/101-system-architecture.md) (8)<br>[102 Installation and packages](notes/102-installation-and-packages.md) (12)<br>[103 GNU and Unix commands](notes/103-gnu-and-unix-commands.md) (26)<br>[104 Devices and filesystems](notes/104-devices-and-filesystems.md) (14) | [105 Shells and scripting](notes/105-shells-and-scripting.md) (8)<br>[106 User interfaces and desktops](notes/106-user-interfaces-and-desktops.md) (4)<br>[107 Administrative tasks](notes/107-administrative-tasks.md) (12)<br>[108 Essential services](notes/108-essential-services.md) (12)<br>[109 Networking](notes/109-networking-fundamentals.md) (14)<br>[110 Security](notes/110-security.md) (10) |
| Format | 60 questions, multiple choice and fill in the blank, 90 minutes | the same |
| To pass | 500 points on a scale from 200 to 800 | the same |

The numbers in brackets are the questions about each topic. In the exam, an objective has as many questions as its weight, so spend your time where the weights are: [objectives.toml](objectives.toml) lists them all.

The details can change. Before you register, check [LPI's page about LPIC-1](https://www.lpi.org/our-certifications/lpic-1-overview/) and the [official objectives](https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0). These notes were last compared with both on 24 December 2026.

## What you need

A Linux machine with [Podman](https://podman.io), Bash and Python 3.11 or later. No root. For the virtual machine, `/dev/kvm` should be available, or it will be slow, and it takes about 1.5 GB of memory while it runs. With all images, plan for 4 GB on the disk.

There is nothing to install: `./lab` builds each machine when you first need it. It needs nothing else of bashOS, and on a machine that has bashOS, `bashos lpic-1 start 103.7` works from any directory.

## The practice machines

| Machine | What it is | For |
| --- | --- | --- |
| `debian` | Container, Debian 13 with systemd, cron, rsyslog, Postfix, CUPS, SSH | Most labs |
| `rocky` | Container, Rocky Linux 10 | RPM and YUM/DNF; the other end for SSH and networking |
| `suse` | Container, openSUSE Leap 16 | Zypper |
| `vm` | Virtual machine, Debian 13 with UEFI, two empty disks, a USB stick and a second network card | Boot, GRUB, kernel modules, partitions, LVM, `/etc/fstab`, NetworkManager, the clock |

You are `student`, with the password `lpic1` and all rights through `sudo`. root has the same password. The machines reach each other by name and can use the internet, but no port is open to your network.

What you do in them does not change your own computer, so try things out. `./lab reset debian` gives you a fresh machine in seconds.

`./lab console` is the screen of the virtual machine. Run `sudo reboot` in it, and you see GRUB's menu, where `e` edits an entry.

## Working in a machine

These hold for every lab:

- **Answers.** If a task asks for some, the file `~/answers` already has a line `name = ` for each. Write the answer behind the `=`, and leave the name. Ask the machine rather than your memory: `echo "shell = $(which bash)" >> ~/answers` adds a line, and the last one counts.
- **Rights.** You are `student`: begin every command that changes the system with `sudo`. On Debian, `groupadd: command not found` means the same, because only root's `PATH` has `/usr/sbin`.
- **`sudo` and `>`.** Your own shell opens the file behind `>`, without the rights of `sudo`. Write `echo 'text' | sudo tee /etc/file`, or `sudo tee -a` to add a line and keep the others.
- **Directories.** Neither `cp` nor `tee` creates the directory that a file goes into: `mkdir -p ~/old && cp -a letters ~/old/`.
- **Quotes.** Between two `'` there cannot be a third one: write `"It's"`. In `"..."`, put a `\` before `$` and `"` that you mean as text.
- **The result.** Look at it with another command than the one that made it, for example `id` after `useradd`.

## How to study

1. Read the notes for one objective, and try the commands in `./lab shell`.
2. Do its lab: `./lab start 104.3`. Work from the manual pages first, and open `./lab solution` only afterwards. It explains why, not only how.
3. Ask yourself: `./lab quiz 104.3`, later `./lab quiz 104`.
4. After the last topic, take `./lab exam 101`. It ends with a list of what went wrong. Go back to step 1 for those.

`./lab list` shows all 41 labs, and which ones you have passed. Only 106.2 (desktops) and 106.3 (accessibility) have none, as the exam asks only for awareness of them. `./lab help` lists every command.

Two things to remember about the exam:

- It asks about commands and files that current systems no longer have, such as `ifconfig`, `/etc/inittab` or GRUB Legacy. The notes include them.
- You have to type some answers: a command, a path, an option. Practise typing, not only recognising.

There are three times as many questions as in the two exams, so a third mock exam can still be a different one. They are written for this course. They are not questions from the real exam, and the score of a mock exam is not an LPI score.

## The same topics, told in other ways

Three sister sites cover the ten topics too. Each piece leads back to the labs here, so you can start wherever you like:

- **[IT-Journey](https://it-journey.dev/quests/codex/paladins-oath/)** makes an epic quest of the course, *The Paladin's Oath*: ten chapters, and a gate to pass after each exam's topics.
- **[bash-365.com](https://www.bash-365.com/tools/business/what-lpic-1-proves/)** shows in five parts what the skills are worth to a business, and how to use a lab when you hire or train someone.
- **[lifehacker.dev](https://lifehacker.dev/tools/bashos-lpic-1-honest-review/)** runs everything for real and then makes fun of it. It has also reviewed this course, and [an AI took both mock exams](https://lifehacker.dev/posts/2026/12/25/perfect-score-broken-lab/) there.

Their pictures are screenshots of these labs, in [CHUI](../chui/README.md), the terminal environment of bashOS for macOS. Its highlighting makes a long session easier to read. You do not need it: `./lab shell` opens plain Bash, and the commands are the same.

| Topic | Quest | For a business | Satire |
| --- | --- | --- | --- |
| [101](notes/101-system-architecture.md) | [The First Light](https://it-journey.dev/quests/0010/paladins-oath-01-the-first-light/) | [Servers you can rebuild on purpose](https://www.bash-365.com/tools/business/servers-you-can-rebuild/) | [The commands that left your server](https://lifehacker.dev/hacks/linux-exam-commands-that-left-your-server/) |
| [102](notes/102-installation-and-packages.md) | [The Stocked Keep](https://it-journey.dev/quests/0010/paladins-oath-02-the-stocked-keep/) | [Servers you can rebuild on purpose](https://www.bash-365.com/tools/business/servers-you-can-rebuild/) | [The commands that left your server](https://lifehacker.dev/hacks/linux-exam-commands-that-left-your-server/) |
| [103](notes/103-gnu-and-unix-commands.md) | [The River of Text](https://it-journey.dev/quests/0011/paladins-oath-03-the-river-of-text/) | [Scripts your auditor can read](https://www.bash-365.com/tools/business/scripts-your-auditor-can-read/) | [Why uniq lies until you sort](https://lifehacker.dev/hacks/sort-uniq-count-tally/) |
| [104](notes/104-devices-and-filesystems.md) | [The Vault Foundations](https://it-journey.dev/quests/0011/paladins-oath-04-the-vault-foundations/) | [Servers you can rebuild on purpose](https://www.bash-365.com/tools/business/servers-you-can-rebuild/) | [One wrong line in fstab](https://lifehacker.dev/hacks/fstab-typo-nofail-findmnt-verify/) |
| [105](notes/105-shells-and-scripting.md) | [The Written Ritual](https://it-journey.dev/quests/0100/paladins-oath-05-the-written-ritual/) | [Scripts your auditor can read](https://www.bash-365.com/tools/business/scripts-your-auditor-can-read/) | [Make Bash fail loudly](https://lifehacker.dev/hacks/bash-strict-mode-fail-loudly/) |
| [106](notes/106-user-interfaces-and-desktops.md) | [The Looking Glass](https://it-journey.dev/quests/0100/paladins-oath-06-the-looking-glass/) | [Accounts, schedules and logs as controls](https://www.bash-365.com/tools/business/accounts-schedules-and-logs/) | [A monitor lab with no monitor](https://lifehacker.dev/tools/bashos-lpic-1-honest-review/) |
| [107](notes/107-administrative-tasks.md) | [The Keeper's Roster](https://it-journey.dev/quests/0101/paladins-oath-07-the-keepers-roster/) | [Accounts, schedules and logs as controls](https://www.bash-365.com/tools/business/accounts-schedules-and-logs/) | [Locked out by my own umask](https://lifehacker.dev/hacks/umask-follows-you-through-sudo/) |
| [108](notes/108-essential-services.md) | [The Daemons' Watch](https://it-journey.dev/quests/0110/paladins-oath-08-the-daemons-watch/) | [Accounts, schedules and logs as controls](https://www.bash-365.com/tools/business/accounts-schedules-and-logs/) | [The commands that left your server](https://lifehacker.dev/hacks/linux-exam-commands-that-left-your-server/) |
| [109](notes/109-networking-fundamentals.md) | [The Roads Between](https://it-journey.dev/quests/1000/paladins-oath-09-the-roads-between/) | [Network and host checks you can repeat](https://www.bash-365.com/tools/business/network-and-host-checks/) | [The commands that left your server](https://lifehacker.dev/hacks/linux-exam-commands-that-left-your-server/) |
| [110](notes/110-security.md) | [The Last Watch](https://it-journey.dev/quests/1011/paladins-oath-10-the-last-watch/) | [Network and host checks you can repeat](https://www.bash-365.com/tools/business/network-and-host-checks/) | [Your server may have two roots](https://lifehacker.dev/hacks/find-every-uid-0-account/) |

## Changing things

[AGENTS.md](AGENTS.md) explains the layout, how to write a lab, and the tests.

---

[MIT](../LICENSE). An independent project, neither made nor endorsed by the Linux Professional Institute. LPI and LPIC are its trademarks.
