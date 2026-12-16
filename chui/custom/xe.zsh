# xe.zsh — manage, monitor, and connect to the x870e server (SteamOS, rootless Podman) from the Mac.
# Auto-loaded by oh-my-zsh ($ZSH_CUSTOM). Everything hangs off one command:
#
#   xe                    ssh shell on the box (deck@steamdeck.local)
#   xe dash [--rebuild|--kill|--gpu-tools]  live tmux dashboard on the box (xe-dash): F1 dash, F2 containers, F3 gpu, F4 gpu procs, F5 net
#   xe wake | status      power it on (WoL) / reachability + health verdicts
#   xe health [--watch N|--stack]  health verdicts (xe-health)
#   xe boot [N|show|list|doc|--screen] the last boot: findings, timing + a health check now (bashos boot); --screen reopens
#                         it and the monitors on the box's display (Firefox tabs, twindash UI), as after every boot
#   xe apps [--watch N|--json]     what the containers are doing: cpu/mem/net/logs + each app's own numbers
#   xe metrics up|down|status|logs|purge   the twindash stack (prometheus :9091 + grafana :3003); up = twindash deploy
#   xe twin [--rebuild|--kill|--local]     twindash terminal UI: Grafana's boards in tmux, then btop/amdgpu_top/nethogs
#   xe ps                 container status (podman)
#   xe sh [name]          shell INTO a container (menu if no name)
#   xe logs [name] [N]    follow a container's logs, last N lines (menu if no name)
#   xe restart <name>     restart a container
#   xe stacks             compose projects on the box
#   xe compose <proj> ..  docker-compose in the project's dir  (e.g. xe compose fleet ps)
#   xe journal [N]        last N warning+ journal lines this boot;  --top [1h]: grouped into patterns, with verdicts
#   xe triage [cmd]       journal triage on the box: status, top, alerts, show FP, mute FP, selftest (twindash triage)
#   xe alerts [--install|--uninstall|--status|--test]   triage alerts here: list, or the launchd poller (notifications)
#   xe net [--watch N|--top]  interfaces, latency, tcp, LAN exposure vs firewalld, connections (--top: btop's net box)
#   xe top                btop over ssh, with the dash's config (and GPU box once gpu-tools ran)
#   xe gpu                btop's GPU profile: both GPUs' utilization and power over time, a graph box per GPU
#   xe es <path>          elasticsearch query  (e.g. xe es /_cat/indices?v)
#   xe sync [dir]         rsync a repo (default: cwd) to x870e:dev/<name>
#   xe tunnel [up|down|status]   the box's 127.0.0.1 services on this Mac at port + 10000
#   xe ui <app>           open analytics|grafana|kibana|prometheus|phoenix|agents|qdrant|console|site|langgraph|metrics
#   xe vnc                the box's desktop in Screen Sharing (krfb, Desktop Mode only), through the tunnel
#   xe paste | copy       Mac clipboard (or stdin) → the box's, then Ctrl+V in vnc / the box's → the Mac's
#   xe help               this list

# Everything on the box binds 127.0.0.1, so it is reached through `xe tunnel`, at port + 10000 here:
# the Mac runs its own copy of the stack on the same ports. Value: box port[/path ui opens].
typeset -gA _xe_svc=(
  grafana 3001  kibana 5601  prometheus 9090  phoenix 6006  agents 4981  qdrant 6333/dashboard
  console 4001  site 4000  langgraph 8116/docs
  analytics 3003  metrics 9091
  postgres 5432  redis 6379  elasticsearch 9200  ollama 11434
  vnc 5900
)
typeset -ga _xe_web=(grafana kibana prometheus phoenix agents qdrant console site langgraph analytics metrics)
typeset -g _xe_tunnel_sock=~/.ssh/cm-x870e-tunnel
# the desktop's clipboard is Klipper on the session bus (Plasma on Wayland; the box has no wl-copy/xclip).
# python's dbus takes the text on stdin: qdbus would pass it as one argument, which Linux caps at 128 KiB
typeset -g _xe_clip_py='import sys, dbus
k = dbus.Interface(dbus.SessionBus().get_object("org.kde.klipper", "/klipper"), "org.kde.klipper.klipper")
if sys.argv[1] == "set": k.setClipboardContents(sys.stdin.read())
else: sys.stdout.write(k.getClipboardContents())'

_xe_tty() { TERM=xterm-256color command ssh -t x870e "$@" }   # box lacks terminfo for exotic $TERMs
_xe_clip() { command ssh x870e "DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/\$(id -u)/bus python3 -c ${(qq)_xe_clip_py} $1" }  # set|get

_xe_pick_container() {           # sets $REPLY to a running container name
  local -a names
  names=("${(@f)$(command ssh x870e "podman ps --format '{{.Names}}'")}") || return 1
  (( ${#names} )) || { echo "no running containers" >&2; return 1 }
  (( ${#names} == 1 )) && { REPLY=$names[1]; return 0 }
  local c; PS3="container> "
  select c in $names; do [[ -n $c ]] && { REPLY=$c; return 0 }; done
  return 1
}

_xe_tunnel() {
  local s=$_xe_tunnel_sock name p
  case ${1:-up} in
    up)
      command ssh -S $s -O check x870e 2>/dev/null && return 0
      rm -f $s                      # a stale socket would make ssh run without control
      local -a fwd
      for p in ${(v)_xe_svc}; do fwd+=(-L $(( ${p%%/*} + 10000 )):127.0.0.1:${p%%/*}); done
      command ssh -fN -M -S $s -o ControlPersist=no -o ExitOnForwardFailure=yes \
        -o ServerAliveInterval=30 $fwd x870e ;;
    down)   command ssh -S $s -O exit x870e ;;
    status)
      command ssh -S $s -O check x870e 2>&1 || return 1
      for name in ${(ko)_xe_svc}; do
        p=$_xe_svc[$name]
        printf '  %-14s localhost:%-6s (box :%s)\n' $name $(( ${p%%/*} + 10000 )) ${p%%/*}
      done ;;
    *) echo "usage: xe tunnel [up|down|status]" >&2; return 1 ;;
  esac
}

xe() {
  local cmd=$1; (( $# )) && shift
  case $cmd in
    ""|shell)   _xe_tty ;;
    dash)       xe-dash "$@" ;;
    wake)       # eno1's MAC, to the /22's broadcast; needs WoL armed on the box (BIOS + NetworkManager)
      python3 -c 'import socket
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
s.sendto(b"\xff" * 6 + bytes.fromhex("b082e2a95fc6") * 16, ("192.168.7.255", 9))' &&
        echo "magic packet sent — give it a minute, then: xe status" ;;
    status)
      if command ssh -o ConnectTimeout=3 -o ControlPath=none x870e true 2>/dev/null; then
        echo "x870e: up"; xe-health
      else
        echo "x870e: unreachable — try: xe wake"
      fi ;;
    health)     xe-health "$@" ;;
    apps)       # the box-side sampler; --json streams back without a tty
      xe-dash --sync || return 1
      if [[ $1 == --json ]]; then command ssh x870e "python3 ~/.local/share/xe-dash/apps.py --json"
      else _xe_tty "python3 ~/.local/share/xe-dash/apps.py ${(j: :)${(qq)@}}"; fi ;;
    metrics)    # the twindash stack on the box (~/github/twindash); `up` re-deploys it from the checkout
      if [[ $1 == up ]]; then twindash deploy x870e
      else _xe_tty "cd ~/.local/share/twindash && python3 -m twindash ${(j: :)${(qq)@}}"; fi ;;
    twin)       twindash tui x870e "$@" ;;
    boot)       # `bashos boot` on the box (docs/BOOT.md in bashos); boot-review is the older tool it replaced
      local bb='b=~/bashos/bin/bashos; [ -x "$b" ] && set -- "$b" boot || set -- ~/.local/bin/boot-review; "$@"'
      case $1 in
        --screen)       command ssh x870e "$bb screen --force --no-wait" ;;
        show|list|dir|doc) _xe_tty "$bb ${(j: :)${(qq)@}}" ;;
        *)              _xe_tty "export COLUMNS=$COLUMNS; $bb summary ${(j: :)${(qq)@}}" ;;
      esac ;;
    ps)     command ssh x870e "podman ps -a --sort names --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'" ;;
    sh)
      local name=${1:-}
      [[ -z $name ]] && { _xe_pick_container || return 1; name=$REPLY }
      _xe_tty "podman exec -it ${(qq)name} sh -c 'command -v bash >/dev/null && exec bash || exec sh'" ;;
    logs)
      local name=${1:-} tail=${2:-100}
      [[ -z $name ]] && { _xe_pick_container || return 1; name=$REPLY }
      _xe_tty "podman logs -f --tail ${(qq)tail} ${(qq)name}" ;;
    restart)
      [[ -z $1 ]] && { echo "usage: xe restart <container>" >&2; return 1 }
      command ssh x870e "podman restart ${(qq)1}" ;;
    stacks)
      command ssh x870e "podman ps -a --format json | jq -r '
        [\"PROJECT\", \"RUNNING\", \"DIR\"], (group_by(.Labels[\"com.docker.compose.project\"])[]
        | [(.[0].Labels[\"com.docker.compose.project\"] // \"(none)\"),
           \"\(map(select(.State == \"running\")) | length)/\(length)\",
           ([.[].Labels[\"com.docker.compose.project.working_dir\"] // empty] | unique | join(\" \"))])
        | @tsv' | column -t -s \$'\t'" ;;
    compose)    # cd to the project's working dir from its container labels (fallback: ~/<proj>)
      local proj=$1; shift 2>/dev/null
      [[ -z $proj ]] && { echo "usage: xe compose <project> <args...>  (projects: xe stacks)" >&2; return 1 }
      local script='export PATH="$HOME/.local/bin:$PATH" DOCKER_HOST="unix://${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/podman/podman.sock"
p=$1; shift
dir=$({ podman ps --format json --filter "label=com.docker.compose.project=$p"
        podman ps -a --format json --filter "label=com.docker.compose.project=$p"; } |
      jq -rs "add | map(.Labels[\"com.docker.compose.project.working_dir\"] // empty) | first // empty")
[[ -n $dir ]] && cd "$dir" && exec docker-compose -p "$p" "$@"
[[ -d ~/$p ]] && cd ~/"$p" && exec docker-compose "$@"
echo "xe: no compose project or ~/$p (see: xe stacks)" >&2; exit 1'
      _xe_tty "bash -c ${(qq)script} xe ${(qq)proj} ${(j: :)${(qq)@}}" ;;
    journal)    # podman logs container stderr as err: drop filebeat's 30 s self-metrics and ollama's per-request lines
      [[ $1 == --top ]] && { xe triage top --since ${2:-1h} --limit $(( LINES > 20 ? LINES - 6 : 30 )); return }
      command ssh x870e "journalctl -b -p warning -o short --no-hostname --no-pager -q |
        grep -v -E ' ollama\[[0-9]+\]: |Non-zero metrics in the last' | tail -n ${(qq)${1:-40}} |
        cut -c1-$(( COLUMNS > 40 ? COLUMNS : 200 ))" ;;
    triage)     # twindash triage: the daemon on the box groups the journal into patterns, alerts, asks the local LLM
      _xe_tty "cd ~/.local/share/twindash && COLUMNS=$COLUMNS python3 -m twindash triage ${(j: :)${(qq)@:-status}}" ;;
    alerts)     # the launchd poller (chui bin/xe-alerts) turns the box's alerts into macOS notifications
      local plist=~/Library/LaunchAgents/com.chui.xe-alerts.plist label=com.chui.xe-alerts
      local script=${${(%):-%x}:A:h:h}/bin/xe-alerts
      case $1 in
        --install)
          mkdir -p ~/Library/LaunchAgents ~/Library/Logs
          cat > $plist <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$label</string>
  <key>ProgramArguments</key><array><string>${commands[python3]:-/usr/bin/python3}</string><string>$script</string></array>
  <key>StartInterval</key><integer>60</integer>
  <key>RunAtLoad</key><true/>
  <key>EnvironmentVariables</key><dict><key>PATH</key><string>/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin</string></dict>
  <key>StandardOutPath</key><string>$HOME/Library/Logs/xe-alerts.log</string>
  <key>StandardErrorPath</key><string>$HOME/Library/Logs/xe-alerts.log</string>
</dict></plist>
PLIST
          launchctl bootout gui/$UID/$label 2>/dev/null
          launchctl bootstrap gui/$UID $plist && echo "xe-alerts: polling x870e every 60 s ($plist)" ;;
        --uninstall) launchctl bootout gui/$UID/$label 2>/dev/null; rm -f $plist; echo "xe-alerts removed" ;;
        --status)
          launchctl print gui/$UID/$label 2>/dev/null | grep -E '^\s*(state|last exit code|runs) ' || echo "xe-alerts: not installed (xe alerts --install)"
          tail -n 5 ~/Library/Logs/xe-alerts.log 2>/dev/null ;;
        --test) xe triage test-alert && echo "the poller shows it within a minute" ;;
        *) xe triage alerts "$@" ;;
      esac ;;
    net)        # the box-side sampler (net.py); --top is btop's network profile, the net box filling the screen
      case $1 in
        --top)   xe-dash --net ;;
        --watch) xe-dash --sync && _xe_tty "python3 ~/.local/share/xe-dash/net.py --watch ${(qq)${2:-2}}" ;;
        "")      xe-dash --sync && _xe_tty "python3 ~/.local/share/xe-dash/net.py" ;;
        *)       echo "usage: xe net [--watch N|--top]" >&2; return 1 ;;
      esac ;;
    top)        xe-dash --top ;;
    gpu)        xe-dash --gpu ;;
    es)
      [[ -z $1 ]] && { echo "usage: xe es </index/_search?...>" >&2; return 1 }
      local out
      out=$(command ssh x870e "curl -s ${(qq):-http://127.0.0.1:9200$1}")
      print -r -- "$out" | python3 -m json.tool 2>/dev/null || print -r -- "$out" ;;
    sync)
      local src=${1:-$PWD}; src=${src:A}
      local name=${src:t}
      [[ -d $src ]] || { echo "not a directory: $src" >&2; return 1 }
      echo "rsync $src → x870e:dev/$name/"
      command ssh x870e "mkdir -p dev" &&
      rsync -a --exclude node_modules --exclude _site --exclude .jekyll-cache \
        --exclude __pycache__ --exclude .venv --exclude .next --exclude test-results \
        "$src/" "x870e:dev/$name/" ;;
    tunnel)     _xe_tunnel "$@" ;;
    ui)
      [[ -n $1 && ${_xe_web[(Ie)$1]} -gt 0 ]] || { echo "apps: $_xe_web" >&2; return 1 }
      local p=$_xe_svc[$1]; local port=${p%%/*}
      _xe_tunnel up || return 1
      open "http://localhost:$(( port + 10000 ))${p#$port}" ;;
    vnc)        # krfb, tunnelled: VNC is plaintext and :5900 is LAN-only; 15900 also dodges the Mac's own sharing port
      local port=$_xe_svc[vnc]
      _xe_tunnel up || return 1
      # a tunnel started before vnc joined _xe_svc lacks the forward; re-adding an existing one is a no-op
      command ssh -S $_xe_tunnel_sock -O forward -L $(( port + 10000 )):127.0.0.1:$port x870e || return 1
      command ssh x870e "ss -Hltn 'sport = :$port' | grep -q ." || {
        echo "x870e: nothing listens on :$port — krfb only runs in Desktop Mode; start it there" >&2; return 1 }
      open "vnc://localhost:$(( port + 10000 ))" ;;
    paste)      # trailing newlines dropped, so a paste into a shell doesn't run it
      local text
      text=$(if [[ -t 0 ]]; then pbpaste; else cat; fi)
      [[ -n $text ]] || { echo "nothing to paste" >&2; return 1 }
      print -rn -- "$text" | _xe_clip set && echo "x870e clipboard ← ${#text} chars (Ctrl+V there)" ;;
    copy)
      local text
      text=$(_xe_clip get) || return 1
      print -rn -- "$text" | pbcopy && echo "Mac clipboard ← ${#text} chars from x870e" ;;
    help|*)
      sed -n '4,31p' ${(%):-%x} | sed 's/^# \{0,3\}//' ;;
  esac
}

_xe_cached() {                   # $1 cache name, $2 remote command → one entry per line, refreshed after 60 s
  local cache="${XDG_CACHE_HOME:-$HOME/.cache}/chui/xe-$1"
  mkdir -p "${cache:h}"
  if [[ ! -s $cache ]] || (( $(date +%s) - $(stat -f %m "$cache" 2>/dev/null || echo 0) > 60 )); then
    command ssh -o ConnectTimeout=1 -o BatchMode=yes x870e "$2" >|"$cache" 2>/dev/null || true
  fi
  [[ -s $cache ]] && print -r -- "$(<$cache)"
}

_xe() {
  local -a cmds apps
  cmds=(
    'shell:ssh shell on the box'
    'dash:live tmux dashboard'
    'wake:power on (Wake-on-LAN)'
    'status:reachability + health'
    'health:health verdicts'
    'apps:what the containers are doing'
    'metrics:analytics stack (twindash: prometheus + grafana, a year of history)'
    'twin:twindash terminal UI, the same boards as grafana'
    'boot:last boot report + health now; --screen reopens it on the box'
    'ps:container status'
    'sh:shell into a container'
    'logs:follow container logs'
    'restart:restart a container'
    'stacks:compose projects on the box'
    'compose:docker-compose in a project dir'
    'journal:warning+ journal lines; --top grouped into patterns'
    'triage:journal triage on the box (patterns, alerts, LLM verdicts)'
    'alerts:triage alerts; --install the notification poller'
    'net:interfaces, latency, exposure, connections; --top btop net box'
    'top:btop over ssh'
    'gpu:btop GPU profile, utilization and power over time'
    'es:elasticsearch query'
    'sync:rsync cwd to x870e:dev/<name>'
    'tunnel:forward box services to port + 10000'
    'ui:open a web app through the tunnel'
    'vnc:desktop in Screen Sharing (krfb, Desktop Mode only)'
    'paste:Mac clipboard (or stdin) to the box clipboard, for Ctrl+V over vnc'
    'copy:box clipboard to the Mac clipboard'
    'help:this list'
  )
  apps=(
    'analytics:machine analytics, a year of history :3003'
    'metrics:the analytics prometheus :9091'
    'grafana:dashboards :3001'
    'kibana:logs :5601'
    'prometheus:metrics :9090'
    'phoenix:LLM traces :6006'
    'agents:live Claude Code activity, Agents Observe :4981'
    'qdrant:vector db :6333'
    'console:fleet console :4001'
    'site:jekyll in devenv :4000'
    'langgraph:langgraph dev API :8116'
  )
  local state
  _arguments -C \
    '1:xe command:->cmds' \
    '*::arg:->args'
  case $state in
    cmds) _describe -t commands 'xe' cmds ;;
    args)
      case $words[1] in
        ui)      _describe -t apps 'app' apps ;;
        tunnel)  compadd up down status ;;
        dash)    compadd -- --rebuild --kill --sync --gpu-tools --top --gpu --net ;;
        health)  compadd -- --watch --stack ;;
        apps)    compadd -- --watch --json ;;
        net)     compadd -- --watch --top ;;
        metrics) compadd up down status logs purge ;;
        twin)    compadd -- --rebuild --kill --local ;;
        boot)    compadd -- show list dir doc --screen ;;
        triage)  compadd top status alerts patterns show judge mute unmute ack selftest test-alert install ;;
        alerts)  compadd -- --install --uninstall --status --test --since --min ;;
        journal) compadd -- --top ;;
        sh|logs|restart)
          compadd -X 'container' -- ${(f)"$(_xe_cached ps "podman ps --format '{{.Names}}'")"} ;;
        compose)
          (( CURRENT == 2 )) && compadd -X 'project' -- ${(f)"$(_xe_cached projects \
            "podman ps -a --format json | jq -r '.[].Labels[\"com.docker.compose.project\"] // empty' | sort -u")"} ;;
        sync)    _files -/ ;;
      esac
      ;;
  esac
}

alias xe='noglob xe'
compdef _xe xe
