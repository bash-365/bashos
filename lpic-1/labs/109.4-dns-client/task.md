---
machines: debian rocky
---
# Control how names are resolved

Objective 109.4

1. Make the names `intranet.lpic1.test` and `intranet` resolve to `10.50.0.10` on this machine, without a DNS server.
2. That does not work yet, because of another setting. Find it, and make the machine ask its local files first, and then DNS.
3. In `~/answers`, fill in:
   - `nameserver`: the address of the DNS server that this machine asks
   - `rocky_address`: the IPv4 address that this DNS server gives for the name `rocky`
4. Add `lpic1.test` to the domains in which short names are searched. Keep what is already there.

In a container, `/etc/hosts` and `/etc/resolv.conf` can be written, but not replaced: an editor or `tee` works, `sed -i` may not.

Useful: `/etc/hosts`, `/etc/nsswitch.conf`, `/etc/resolv.conf`, `getent hosts`, `dig @server name`, `host`
