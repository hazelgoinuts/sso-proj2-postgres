# sourced by matrix scripts: abort when the power state differs from the one at start
POWER0="$(pmset -g batt | grep -o "'.*Power'") lpm=$(pmset -g | awk '/lowpowermode/{print $2}')"
power_now() { echo "$(pmset -g batt | grep -o "'.*Power'") lpm=$(pmset -g | awk '/lowpowermode/{print $2}')"; }
guard() {
  local now; now="$(power_now)"
  if [ "$now" != "$POWER0" ]; then
    echo "POWER STATE CHANGED: start [$POWER0] now [$now]; this round is void" >&2
    exit 4
  fi
}
