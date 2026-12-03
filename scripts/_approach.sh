# shellcheck shell=bash
# Sourced by the run scripts. Exports PAYRA_APPROACH (A or B):
# an explicit environment value wins, otherwise the approach recorded by
# ./setup/install_model.sh, otherwise B.
PX4_ROOT="${PX4_ROOT:-$HOME/src/PX4-Autopilot}"
if [[ -z "${PAYRA_APPROACH:-}" ]]; then
  _marker="$PX4_ROOT/Tools/simulation/gz/models/payra/PAYRA_APPROACH"
  if [[ -f "$_marker" ]]; then
    PAYRA_APPROACH="$(head -n1 "$_marker")"
  else
    PAYRA_APPROACH=B
  fi
  unset _marker
fi
export PAYRA_APPROACH
