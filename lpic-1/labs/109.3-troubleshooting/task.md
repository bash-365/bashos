---
machines: debian rocky
---
# Configure and repair a network by hand

Objective 109.3

1. The interface `lab0` is down and has no address. Bring it up with the address `10.50.0.2/24`.
2. Add a route: the network `10.60.0.0/16` is reached through `10.50.0.1`.
3. This machine cannot reach the machine `rocky`, although the name resolves. Find out why, and repair it.
4. An unknown program waits for TCP connections. In `~/answers`, fill in:
   - `port`: its port, which is between 7000 and 7999
   - `program`: its name

Nothing has to survive a reboot here.

Useful: `ip address`, `ip link`, `ip route`, `ip route get`, `ping`, `ss -tlnp`, `tracepath`
