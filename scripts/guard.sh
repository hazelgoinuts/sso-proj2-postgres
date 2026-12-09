# Sourced by matrix scripts.
# 1. Hold one power assertion for the whole matrix. Per-run `caffeinate -i` left
#    gaps between runs; on 12-10 04:08 the Mac idle-slept in such a gap and the
#    following runs executed in DarkWake at about half the throughput.
#    -u forces a full (user) wake, -d/-i/-m/-s keep display, idle, disk and system awake.
caffeinate -dimsu -w $$ &
sleep 1
# 2. Abort when the power state changes or the machine slept since the matrix started.
power_now() { echo "$(pmset -g batt | grep -o "'.*Power'") lpm=$(pmset -g | awk '/lowpowermode/{print $2}') slept=$(sysctl -n kern.sleeptime)"; }
POWER0="$(power_now)"
guard() {
  local now; now="$(power_now)"
  if [ "$now" != "$POWER0" ]; then
    echo "POWER/SLEEP STATE CHANGED: start [$POWER0] now [$now]; this round is void" >&2
    exit 4
  fi
}
