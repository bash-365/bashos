# Plan: Proxmox VE as bash-365's datacenter on the X870E

> The X870E becomes an always-on Proxmox VE hypervisor (open source, AGPLv3), and bash-365's private platform runs on it as guests that OpenTofu declares and Proxmox Backup Server backs up: the fleet's workload node, the session host, bashOS, local models, CI runners and a development instance, none reachable from the internet.

- **Status:** proposed, 2026-12-15. Decisions DC1–DC7 below are the maintainer's, and each phase starts once the decisions it depends on are made. Nothing here touches the machine before Phase 2. Every step that does is the maintainer's to run: an agent never writes a real disk.
- **Revises:** [ADR 0005](../adr/0005-bashos-is-amrchy-plus-a-layer.md) decision 6 (bashOS installs onto the SATA SSD); in the hub, [ONPREM-COMPUTE.md](https://github.com/bamr87/bamr87/blob/main/docs/ONPREM-COMPUTE.md) § 2 (the node's operating system) and [PLATFORM.md](https://github.com/bamr87/bamr87/blob/main/docs/PLATFORM.md)'s "host OS ◀── bashOS on Amrchy". ADR 0007 records the outcome. ADR 0006 is the amrchy foundation's, drafted in [#141](https://github.com/bash-365/bashos/issues/141).
- **Builds on:** the hub's ADR 0003 (nodes, OpenTofu, Ansible), ADR 0020 (the platform on Google Cloud), ADR 0022 (the local coding model) and ADR 0023 (the edge-only Mac); here, [ADR 0004](../adr/0004-one-os.md) (one-os) and the [Amrchy foundation plan](amrchy-foundation.md) (its D3).
- **Tracked in:** epic [#181](https://github.com/bash-365/bashos/issues/181), with one issue per phase, [#182](https://github.com/bash-365/bashos/issues/182) to [#188](https://github.com/bash-365/bashos/issues/188). Each phase's work items are its sub-issues, labelled `proxmox-datacenter`.

## The shift

Today the X870E is the fleet's workload node in practice (ADR 0023, since 2026-12-01) and a gaming desktop. It is one SteamOS install, on one kernel, run by one user. The stores and planes run in rootless Podman beside Steam, the browser and the KDE session, so a game, a desktop crash or a SteamOS update takes them down together. In the hub's model the node is `enabled: false` and `backup: null`, and it is "the node only while it runs bashOS". bashOS was never installed on it. The SATA SSD reserved for bashOS now holds a Steam library and model files.

After this plan the machine is a hypervisor named `xe`, and each role is a guest with its own kernel or container, its own resources, snapshots and nightly backup. The guests are declared in OpenTofu (the `bpg/proxmox` provider), the tool ADR 0003 already chose, and configured by the Ansible that ADR 0003 planned. The fleet's `nodes:` model does not change: the workload node keeps the name `x870e` and is now a VM. The guests boot the Debian 13 cloud image that ADR 0020 puts on Google Cloud, so a service moves between the local datacenter and the cloud without being rewritten. An off-box backup copy finally gives `backup:` a value, which unblocks ADR 0003's rule on durable data.

## Where things stand

Read on the machine on 2026-12-15, unless noted.

| | |
| --- | --- |
| Machine | ASUS ROG Crosshair X870E Dark Hero, Ryzen 9 9950X3D2 (16 cores, 32 threads), 64 GB DDR5, Radeon RX 9070 XT (16 GB) and the CPU's Radeon Graphics |
| NVMe, 2 TB Gen5 | SteamOS 3.9. Of `/home`'s 1.3 TB, Steam is 960 GB. bash-365's working state is about 200 GB: Podman storage 62 GB, the hub checkout 47 GB, Flatpak data 72 GB |
| SATA SSD, 2 TB | ext4 at `/var/mnt/fast`: `SteamLibrary`, `llm`, `openlibrary`, 141 GB in all. The machine profile still calls it empty (2026-11-13) |
| HDD, 8 TB | ext4 at `/var/mnt/llm`: `archive`, `backup`, `models`, `datasets` and others, 12 GB used |
| Network | `eno1`, a Realtek RTL8126 (5 GbE), linked at 2.5 Gb/s by DHCP on the 192.168.4.0/22 LAN. `eno2`, a Realtek RTL8127 (10 GbE), has no link. Wi-Fi is off |
| Virtualization | SVM is on and `/dev/kvm` exists. SteamOS boots with `amd_iommu=off`, so this board's IOMMU groups have never been read |
| Workloads | 58 containers and 44 volumes. Running: the fleet core (Postgres, Redis, Elasticsearch, Logstash, Kibana, Filebeat, Prometheus, Grafana, the OTel collector, Phoenix, Qdrant, the console, MCP and devenv), twindash, Home Assistant, agents-observe and `xe-smb`. The project stacks (djangoerp, law-ai, zer0-cms, fredgar-ai, it-journey, ragio-ai) are stopped. The bash-365 Harness Console runs natively on :4003 |
| Proxmox | one-os's `manifest.yaml` pins the Proxmox VE 9.2 installer as an optional ISO. The current release is 9.3 (November 2026), which boots kernel 7.0 by default, with 7.3 as an opt-in |

Kernel check against the [machine profile](../../one-os/machines/x870e-dark-hero.yaml): 7.0 drives both Ethernet ports (the RTL8126 first in 6.9, the RTL8127 in 6.16). The MT7927 Wi-Fi needs 7.2, so it works only on the opt-in 7.3 kernel, and a wired server does not need it. The RX 9070 XT's first kernel is still `TBD` in the profile; Phase 2 records it.

## Target shape

```text
 Mac · EDGE (ADR 0023)                   xe · Proxmox VE 9.3 on the X870E, always on
 editor · browser · Claude Code  ─ssh─▶  host: ZFS on the SATA SSD · firewall · SDN · iGPU console
 xe CLI · link (forwarding-only)         │
                                         ├─ vmbr0 ─ LAN: the host alone (ssh, :8006)
                                         └─ zone "fleet": a private /24, SNAT + DHCP, every guest
                                             ├─ x870e    VM  Debian 13   the fleet's workload node: stores + planes
                                             ├─ session  VM  Debian 13   Claude Code, checkouts, VS Code Remote-SSH, consoles
                                             ├─ ai       CT              Ollama / llama.cpp on the RX 9070 XT (host driver)
                                             ├─ pbs      CT              Proxmox Backup Server, datastore on the HDD
                                             ├─ home     VM              Home Assistant (household, not the platform)
                                             ├─ bashos   VM  bashOS ISO  the product on its machine (on demand)
                                             ├─ dev      VM  Debian 13   ADR 0020's development instance (on demand)
                                             └─ runner-* VM              ephemeral GitHub Actions runners, nested KVM
 NVMe: SteamOS, untouched, F8 boot option (DC2, DC3)
 HDD:  PBS datastore · models · datasets · archive          off the box: restic to a bucket (DC6)
 Google Cloud (ADR 0020): the public production node, same image, same compose (DC1)
```

### Guests and the memory budget

Memory is the limit; CPU is overcommitted on purpose.

| Guest | Kind | vCPU | RAM | Disk | Runs |
| --- | --- | --- | --- | --- | --- |
| host | — | — | 4 GiB, plus a 6 GiB cap on the ZFS ARC | the SSD's `rpool` | always |
| `x870e` | VM | 12 | 20 GiB | 400 GB | always |
| `session` | VM | 8 | 10 GiB | 300 GB | always |
| `ai` | CT | 8 | 8 GiB, plus the GPU's 16 GB | models read-only from the HDD | always, except in game mode |
| `pbs` | CT | 2 | 3 GiB | the HDD | always |
| `home` | VM | 2 | 3 GiB | 32 GB | always |
| `bashos` | VM | 4 | 8 GiB | 120 GB | on demand |
| `dev` | VM | 4 | 8 GiB | 60 GB, not backed up | on demand |
| `runner-*` | VM | 8 | 8 GiB | 80 GB scratch | one job, then destroyed |

The always-on guests take about 54 GiB of 64. One on-demand guest fits beside them; two do not. Today the whole box uses 23 GB, including the desktop, so the sizes leave room. Upgrading to 128 GB (2 × 64 GB DDR5) removes the limit. That is a purchase, so it is the maintainer's call (see [Risks](#risks)).

### Storage

- **SATA SSD (WD Blue SA510):** Proxmox VE on ZFS (single disk, lz4) as `rpool`, and every guest disk on `local-zfs`. The ARC is capped at 6 GiB. Its 141 GB move to the HDD first (Phase 1).
- **NVMe:** SteamOS, untouched, and never a Proxmox storage (DC3). If DC2 later retires SteamOS, the NVMe becomes a second pool and guests move onto it live (`qm disk move`).
- **HDD:** keeps its ext4 filesystem and its data. The host mounts it by UUID as the directory storage `bulk`, for ISOs and templates. It also holds the PBS datastore, bind-mounted into `pbs`, and the models and datasets, bind-mounted read-only into `ai`. Being in the same box, it is never the off-box copy (DC6).

### Network and access

- `vmbr0` bridges `eno1`. The host keeps its address through a DHCP reservation. `eno2` (10 GbE) waits for a 10 GbE switch port.
- An SDN simple zone, `fleet`, holds every guest on a private /24 with SNAT to the LAN and the zone's own DHCP. No guest gets a LAN address. This keeps today's posture: everything binds loopback, and Elasticsearch runs with security off.
- The datacenter firewall is on, with inbound traffic dropped by default. The host admits :22 and :8006 from the LAN only. Each guest admits only its role's ports, and only from the zone.
- The Mac's `~/.ssh/config` gains `xe` (the host) and a `ProxyJump xe` for each guest. The `x870e` alias moves to the workload VM, and the link's forwarding-only key (`tools/dash node key`) goes onto that guest. `xe tunnel` keeps its ports. Off-LAN access stays ADR 0003's open overlay decision.
- Sign-in: root and a named admin, `amr@pve`, both with TOTP. Each tool gets its own API token with least privilege: `tofu` (allocate guests in its pools, storage, SDN) and `metrics` (PVEAuditor). Tokens and addresses stay out of the repository, in generated, gitignored inputs, as the hub's `.fleet/nodes/` already does.

## Decisions for the maintainer

| # | Decision | Recommended | Alternative | Why |
| --- | --- | --- | --- | --- |
| DC1 | What the local datacenter hosts, beside ADR 0020 | Everything private: the fleet's stores and planes, the session host, bashOS, local models, CI runners, and ADR 0020's development instance, moved here from Google Cloud. Google Cloud stays the public production host, and nothing on this box is reachable from the internet | Also serve the public platform from here through an outbound tunnel (Cloudflare Tunnel), and supersede ADR 0020 | A box at home has one power feed, one residential uplink and no second site. ADR 0020 decision 8 asks that data outlive the machine and leave it. The development instance holds nothing durable and no client data, so it is the part of ADR 0020 that costs money for nothing a local VM cannot do. Both hosts boot the same Debian image, so moving public hosting here later stays possible |
| DC2 | SteamOS and the RX 9070 XT | The GPU stays on the host's amdgpu driver and serves local models in a container. SteamOS stays on the NVMe as a boot entry (F8), and a gaming session takes the datacenter down until the next boot. If the Phase 5 spike passes, SteamOS also boots as an on-demand VM from its own NVMe, with the GPU handed to it while it runs | Pass the GPU through to a SteamOS VM from day one, or retire SteamOS from this machine | RDNA 4 has no function-level reset. Proxmox forum reports show 9070 XT owners needing hook scripts to rebind amdgpu after a VM stops, and one open report of display corruption on 9.3. Local models (ADR 0022) are the platform's need. A GPU on the host's own driver has no reset problem, and several containers can share it. Retiring SteamOS would reverse the maintainer's choice of 2026-11-13, so it is offered, not recommended |
| DC3 | Where Proxmox installs | The SATA SSD, once its 141 GB have moved to the HDD. SteamOS and its 960 GB Steam library stay untouched on the NVMe | Wipe the NVMe and install there, for the fastest disk from day one | The box holds the only copy of most of its state. Installing on the SATA SSD keeps a working SteamOS one key away (F8) as the rollback for the whole plan. bash-365's working state is about 200 GB, so 2 TB is room enough. If SteamOS is ever retired, the NVMe joins as a second pool without reinstalling |
| DC4 | Where the code lives | The machine's facts in this repo's `one-os/`: the Proxmox system, the install answer file and its QEMU test, the machine profile. The guests in the hub's `infra/proxmox` (OpenTofu, `bpg/proxmox`), beside `infra/gcp` and `infra/node`. The host's configuration in ADR 0003's Ansible. The `xe` CLI in `chui/` | A new `bash-365/datacenter` repository | ADR 0003 puts OpenTofu and Ansible in the hub, and one-os already owns deploying a system to a machine. A third place for node definitions would let them disagree |
| DC5 | Names | The hypervisor is `xe`: the Proxmox node name, the hostname, the SSH alias and the `xe` CLI's target. The fleet's workload node keeps the name `x870e`, now a VM, so `ssh://x870e`, the link, `nodes:` and ADR 0023 keep their addresses | The hypervisor keeps `x870e` and the guests take new names | Across the hub, chui and the link, `x870e` means "where the stores run". Keeping that meaning on the guest that runs them changes fewer references than renaming would |
| DC6 | The off-box copy | PBS backs up every guest nightly to the HDD, for fast restores. Off the box, restic copies database dumps and durable volumes from the `x870e` guest to an object-storage bucket the box can write to but not delete from: ADR 0020's backups bucket, or another provider. PBS's own S3 backend replaces restic once Proxmox takes it out of technology preview | A second PBS at another site, which needs a second machine; or no off-box copy, ADR 0023's status quo | ADR 0003 rule 3 places durable data only on a node whose `backup:` names an off-box target, and `nodes:` expects restic. The HDD is in the same box. PBS 4's S3 datastore is still labelled a technology preview |
| DC7 | The package repository | The no-subscription repository: the same AGPLv3 code, without the enterprise repository | A Community subscription, for the enterprise repository | One node, a homelab cadence, and updates applied by hand in a window. A subscription can be added later without reinstalling |

The maintainer decides these in [#189](https://github.com/bash-365/bashos/issues/189), which drafts ADR 0007.

## Phase 0: decide and rehearse

Tracked in [#182](https://github.com/bash-365/bashos/issues/182).

Nothing on the machine changes in this phase.

1. The maintainer decides DC1–DC7. An agent drafts ADR 0007 with status *Proposed*. It records the decisions and revises ADR 0005 decision 6, and the hub's ONPREM-COMPUTE.md and PLATFORM.md get a pointer to it.
2. **one-os knows Proxmox.** Move the manifest's `proxmox-ve` to 9.3 (`scripts/bump`). Add `proxmox-ve-9` to `one-os/machines/systems.yaml` with its default kernel (7.0) and where that was read. `bin/bashos one-os machine check x870e-dark-hero --system proxmox-ve-9` should then report both Ethernet ports driven and the Wi-Fi not driven, and a T05 case holds that result.
3. **An unattended install.** Write a Proxmox answer file for the X870E. It sets ZFS on the disk a udev filter matches by the SA510's model, never by `/dev/sdX`, plus the host name `xe`, the root key and the timezone. Prepare an ISO from it with `proxmox-auto-install-assistant`. one-os's harness installs that ISO into a QEMU VM with three disks shaped like the machine's, then asserts four things: it chose the SA510-shaped disk, it left the other two untouched, the host answers SSH and the host answers on :8006. These are the counterparts of T50 and T51.
4. **A rehearsal datacenter.** Write the hub's `infra/proxmox` (its contents are listed in Phase 3) against the VM from step 3, run as a nested Proxmox on SteamOS's KVM. It applies the zone, the pools, the template and a test guest, and a backup-and-restore round trip passes. Phase 3 applies the same module to the live host.
5. **A read-only hardware spike.** Boot the one-os home base from a USB stick (Debian live on a 7.2 kernel; it writes no disk) with IOMMU on in the firmware. Record the IOMMU groups of the RX 9070 XT's video and audio functions, the USB controllers, the NVMe controller and both NICs in [hardware-results.md](../../one-os/docs/hardware-results.md). Phase 5's passthrough needs each in a clean group.
6. **Write the firmware checklist**, applied in Phase 2:
   - SVM and IOMMU on.
   - The iGPU as the primary display, so the host console never holds the RX 9070 XT.
   - Power on after AC loss.
   - Wake-on-LAN armed.
   - Boot order: Proxmox first, SteamOS second.

**Done when:** the decisions are recorded, `machine check` passes for Proxmox, the unattended install and the OpenTofu apply both pass in QEMU, and the IOMMU groups are recorded.

## Phase 1: back up and prove the way back

Tracked in [#183](https://github.com/bash-365/bashos/issues/183).

Everything on the box is copied before anything is installed, and the copy is proved by restoring from it. SteamOS keeps working throughout.

1. **Inventory.** Find every checkout under `/home/deck` with unpushed branches, stashes or untracked work. List the secrets that live only here (`.env` files, `~/.claude`, `~/.ssh`, Home Assistant's configuration, `xe-smb`'s password) by path, never by value.
2. Push every branch that can be pushed, and `git bundle` the rest onto the HDD.
3. **Quiesce and export** to `/var/mnt/llm/backup/steamos-<date>/`, with a checksum for each file:
   - `pg_dump` of every Postgres: the fleet's and each project stack's.
   - A Redis `SAVE`.
   - An Elasticsearch snapshot to a filesystem repository.
   - A Prometheus TSDB snapshot and Qdrant snapshots.
   - `podman volume export` of all 44 volumes.
   - Home Assistant's configuration.
4. Move the SATA SSD's 141 GB to the HDD, and point Steam at its library's new place, or at the NVMe's library, which has 603 GB free.
5. Copy the secrets, the bundles and the dumps off the box as well, encrypted, to the Mac. The HDD is in the same box.
6. **Prove it:** restore the fleet's Postgres dump and one volume into scratch containers on the Mac, and compare row counts.

**Done when:** every checkout is pushed or bundled, every store has a checksummed export with one restore checked, and the SATA SSD is empty.

## Phase 2: install the hypervisor

Tracked in [#184](https://github.com/bash-365/bashos/issues/184).

The maintainer's deploy step.

1. Set the firmware from the Phase 0 checklist.
2. Boot the prepared Proxmox ISO from the one-os stick. Before it writes, confirm from the installer's shell that `lsblk -dno NAME,MODEL` shows the SA510 where the answer file expects it, as ADR 0005 asks for bashOS.
3. **The host playbook.** Ansible, from the Mac, run `--check --diff` first:
   - The no-subscription repository, the enterprise repository off, and a full upgrade.
   - The users, TOTP and API tokens described above, and SSH keys only.
   - The datacenter firewall.
   - The ARC cap.
   - IOMMU and the `vfio` modules loaded, with no device bound yet.
   - The HDD mounted as `bulk`.
   - smartd, and NUT if there is a UPS.
   - Wake-on-LAN on `eno1`.
4. Record in `hardware-results.md` what booted, both NICs, and the GPU's driver and kernel. Update the machine profile: Proxmox on the SATA SSD, the archive on the HDD, and the RX 9070 XT's kernel.
5. Select SteamOS from F8 and check that it still boots and works. The rollback is real only once it has been used.

**Done when:** Proxmox VE is up, updated and hardened, `xe` is reachable only as designed, and SteamOS still boots from F8.

## Phase 3: foundations as code

Tracked in [#185](https://github.com/bash-365/bashos/issues/185).

1. **`infra/proxmox` in the hub**, written and rehearsed in Phase 0, now applied to the live host. OpenTofu with `bpg/proxmox`, signed in with the `tofu` token from outside the repository. State lives in `~/.local/state/bamr87-infra/`, like the hub's other modules. `tools/dash infra plan proxmox` and `apply --yes` behave like `infra/node`. CI runs `fmt` and `validate` only.
2. The module declares:
   - the `fleet` zone, its subnet, SNAT and DHCP;
   - the pools `platform`, `ci` and `home`;
   - a Debian 13 cloud-image template with cloud-init;
   - the guests' firewall groups.
3. **PBS.**
   - The `pbs` container, with its datastore on the HDD.
   - A nightly job for every guest in `platform` and `home`.
   - Pruning that keeps 7 daily, 4 weekly and 6 monthly backups.
   - A weekly verify job.
   - PBS's own configuration in the backup.
4. **Monitoring.** `prometheus-pve-exporter`, read with the `metrics` token, and node-exporter on the host. The fleet's Prometheus scrapes both, and twindash's own Prometheus and Grafana fold into the fleet's.
5. **The `xe` CLI learns the hypervisor.**
   - `xe` opens the host's shell, and `xe vm` and `xe ct` list, start and stop guests.
   - `xe backup` shows PBS's state, and `xe health` takes its verdicts from the Proxmox API.
   - `xe wake` keeps `eno1`'s MAC address.
   - `xe ps`, `logs`, `compose` and `sh` reach the `x870e` guest through the jump.
   - boot-review's report moves to the host, and its screen to tty1 on the iGPU.

**Done when:** `tofu plan` against the live host shows no drift, a guest made from the template can be backed up, destroyed and restored from PBS, and the Mac's `xe` reaches the host and the guests.

## Phase 4: move bash-365's workloads

Tracked in [#186](https://github.com/bash-365/bashos/issues/186).

The cutover. Only one copy is primary at a time. Once the guests run, the SteamOS side's containers become a frozen fallback, with their autostart disabled, and are never started beside the guests.

1. **`x870e`.**
   - Install the container engine the hub's playbook provides (rootless Podman, ADR 0023) and put the hub checkout at `~/dev/bamr87`.
   - Set `vm.max_map_count` for Elasticsearch, and bind every service to loopback, as today.
   - Restore the Phase 1 volumes and dumps, then bring the core up from the hub's compose.
2. **The link.** Move the Mac's `x870e` alias to the guest, through `xe`, and install the forwarding-only key there. The console, MCP, Claude Code's OTel export and Kibana should answer on the same `127.0.0.1` ports as before.
3. **`session`.**
   - Claude Code, the checkouts (fresh clones, with working state from the bundles), and VS Code Remote-SSH from the Mac.
   - The bash-365 Harness Console on :4003, and the hub's console. Services that bind-mount the working tree live where the working tree lives (ADR 0003 rule 1).
   - Scheduled loops run as a separate unprivileged user (ONPREM-COMPUTE § 2).
4. **`home`.** Home Assistant, restored from its configuration. The SMB share moves to a small container that serves the HDD.
5. **The hub.** Rewrite `_data/fleet.yml` `nodes.hosts.x870e` for a VM on `xe`: its comment, its `capacity` and its disk. Flipping `enabled` remains ADR 0003's deploy step. The bash-365 instance (`.github`) inherits the change and needs none of its own.
6. **Verify.** `tools/dash node status` and `tools/dash node plan` show no drift. The console's Overview is green, and Grafana and Kibana show fresh data. ADR 0023's backfill is unaffected, because it reads the archive.

**Done when:** the core has run on the `x870e` guest for 7 days with PBS green, and no client of the stores was reconfigured beyond the SSH alias.

## Phase 5: the GPU

Tracked in [#187](https://github.com/bash-365/bashos/issues/187).

DC2's local models, and SteamOS as a guest.

1. **`ai`.**
   - An unprivileged container, given `/dev/dri` and `/dev/kfd` by device passthrough, with the render group mapped.
   - Ollama or llama.cpp on Vulkan, with ROCm from a container image if it is needed (ONPREM-COMPUTE § 3). Models are read-only from the HDD.
   - It listens on the zone, firewalled to `x870e`, `session` and the link.
   - ADR 0022's serving and evaluations run against it, and every consumer's `OLLAMA_URL` moves to it.
2. **The SteamOS spike.** Run it only if DC2 chooses to try.
   - Build a VM with OVMF and q35. Pass through the NVMe controller, both functions of the RX 9070 XT, and a USB controller for the keyboard, pad and headset.
   - A hook script stops `ai` and unbinds amdgpu before the VM starts, then rebinds amdgpu and restarts `ai` after it stops.
   - It passes if all four of these hold:
     - SteamOS boots from its own NVMe, both in the VM and on bare metal.
     - 10 start-stop cycles complete without rebooting the host.
     - A two-hour session shows no display corruption.
     - `ai` gets the GPU back every time.
3. If the spike passes, `xe mode game|work` wraps it. If it fails or is not tried, DC2's fallback stands: `xe mode game --reboot` shuts the guests down cleanly, sets `BootNext` to SteamOS and reboots, and the next boot returns to Proxmox.

**Done when:** the local model answers from `ai` on the GPU, and either `xe mode game` works 10 times out of 10 or the reboot path is tested and documented.

## Phase 6: the platform services

Tracked in [#188](https://github.com/bash-365/bashos/issues/188).

1. **`runner-*`.**
   - A template with the GitHub Actions runner, nested virtualization (`cpu: host`) and privileged Docker.
   - Ephemeral: one job, a fresh clone, then the VM is destroyed.
   - It runs `os-iso`'s build and its unattended KVM install (about an hour on GitHub's runners today), one-os's QEMU suite, and Phase 0's Proxmox rehearsal.
   - An organization runner group limits it to named repositories and workflows. It never runs `pull_request` jobs from forks, because the repositories are public, and it holds no secret beyond the job's own. This is ONPREM-COMPUTE's ephemeral runner and its runner-isolation requirement.
2. **`dev`.**
   - ADR 0020's development instance: zer0-CMS's development stack with made-up content.
   - Never public, holding nothing durable, and excluded from PBS. It is reached through `xe` the way `infra/gcp/dev/up.sh --tunnel` reaches the cloud one.
   - `_data/hosting.yml` `dev:` records the move, as DC1 decides.
3. **`bashos`.** Seed the bashOS ISO unattended with `bashos os iso seed` onto a virtual disk. That is the first install of bashOS on the X870E (ADR 0005, the epic's story 7), now as a VM. `bashos os status` should report all OK, with the result recorded in `hardware-results.md`. It is rebuilt from each release and never holds the only copy of anything.
4. **The off-box copy (DC6).** restic runs on a schedule from `x870e` to the bucket. Drill a restore and record it, and only then set `nodes.hosts.x870e.backup`. ADR 0003 rule 3 is then met, and durable data can be placed on the node (ADR 0003 phase 9).

**Done when:** a runner job builds and installs the bashOS ISO, the development instance answers through the tunnel, and a restore from the off-box copy has been drilled and recorded.

## Operating it

| Cadence | What |
| --- | --- |
| Nightly | PBS backups of every guest except `dev` and the runners; the restic copy off the box |
| Weekly | PBS verify; a read-only `tofu plan` as a drift check; SMART results |
| Monthly | Proxmox updates in a window (host first, then guests, then a reboot and `xe health`); move one-os's manifest pin and `systems.yaml` kernel with them |
| Quarterly | A restore drill: one guest from PBS, one store from the off-box copy |

Runbooks to write: rebuilding the host (the answer file, then Ansible, OpenTofu and a PBS restore: the host holds nothing that is not in one of those), switching GPU modes, and a failed SATA SSD.

## Risks

- **One box, single disks.** Nothing is mirrored. If the SA510 fails, every guest is down until the host is rebuilt and the guests are restored from PBS. A second SSD in a free slot would make `rpool` a ZFS mirror. That is a purchase, so it is the maintainer's call.
- **Memory is the limit.** At 64 GB the always-on guests take about 54 GiB, so runners, `bashos` and `dev` take turns. 128 GB removes that limit. That is also a purchase.
- **RDNA 4 passthrough may never be reliable.** Phase 5 keeps the reboot path as the fallback, and nothing else depends on passthrough.
- **Power.** An always-on datacenter on a home circuit needs a UPS with NUT, so a power cut shuts guests down cleanly. Without one, ZFS keeps the pool consistent, but the databases rely on recovering on their own.
- **Two copies after the cutover.** If the frozen SteamOS copy of the core started, two `x870e`s would diverge. Phase 4 disables its autostart, and the Mac's alias names only the guest.
- **The Amrchy foundation's D3.** If D3 retires Debian 13 as a base, the Debian guests here, and ADR 0020's cloud node, need Amrchy's server edition, which does not exist yet. Until it does, they run Debian 13 cloud images.
- **Wi-Fi.** Proxmox's default kernel does not drive the MT7927, so the host must stay on the cable.

## Out of scope

- Exposing anything on this box to the internet (DC1).
- bash-365.com's hosting (Azure Static Web Apps) and ADR 0020's production node.
- Changes to the NVMe or to SteamOS, except booting it as a guest if Phase 5's spike passes.
- A cluster. This is one node; ADR 0003's phase 10 (k3s) can later run on guests.

## Sources

- Proxmox VE roadmap (9.3, its kernels): <https://pve.proxmox.com/wiki/Roadmap>
- RX 9070 XT reset under VFIO: <https://forum.proxmox.com/threads/amd-rx-7800-9070-xt-vendor-reset.179010/>, <https://forum.proxmox.com/threads/amd-radeon-gpu-passthrough-infamous-reset-bug.186112/>, <https://forum.proxmox.com/threads/rx-9070-xt-passthrough-%E2%80%93-display-corruption-after-18-seconds-proxmox-ve-9-3-1.187941/>
- PBS 4's S3 backend, a technology preview: <https://pbs.proxmox.com/wiki/Roadmap>
- The OpenTofu provider: <https://github.com/bpg/terraform-provider-proxmox>
