# os/install/boot.sh — bashos boot (docs/BOOT.md): each boot captured and checked a few minutes in and, in a
# graphical session, the boot report and the machine's monitors on its screen. The system phase installs the
# units; this enables them and creates ~/.config/bashos/boot.toml once.
# shellcheck shell=bash disable=SC2154  # the _os_* colours come from lib.sh, which install.sh sources first

phase_boot() {
  os_step "boot"
  local mode=${BASHOS_BOOT:-on} conf="$OS_HOME/.config/bashos/boot.toml"
  case $mode in
    on | review) ;;
    off)
      os_log "boot review off (BASHOS_BOOT=off)"
      os_user_systemctl "$OS_USER" disable --now bashos-boot-review.timer 2>/dev/null || true
      os_user_systemctl "$OS_USER" disable bashos-boot-screen.service 2>/dev/null || true
      return 0
      ;;
    *)
      os_warn "BASHOS_BOOT=$mode: on | review | off — using on"
      mode=on
      ;;
  esac
  # The machine's settings (expected devices, known noise, the screen's windows): created once, never rewritten.
  if [[ -f $conf ]]; then
    os_log "${_os_d}kept${_os_0} ${conf/#$OS_HOME/\~}"
  elif os_dry; then
    os_run "create ${conf/#$OS_HOME/\~} from os/config/boot.toml"
  else
    mkdir -p "$(dirname "$conf")"
    install -m 0644 "$OS_DIR/config/boot.toml" "$conf"
    os_ok "created ${conf/#$OS_HOME/\~}"
  fi
  # One unit per call: given a list, systemctl enables none of it when one is missing. Enabled, not started:
  # the timer counts from the user manager's start, so the first capture is at the next boot.
  os_user_systemctl "$OS_USER" enable bashos-boot-review.timer
  if [[ $mode == on ]]; then
    os_user_systemctl "$OS_USER" enable bashos-boot-screen.service
  else
    os_user_systemctl "$OS_USER" disable bashos-boot-screen.service 2>/dev/null || true
  fi
  os_log "boot: $mode — a capture 4 min into each boot$([[ $mode == on ]] && printf ', then the boot screen'); bashos boot summary"
}
