#!/usr/bin/env bash
# Run the v3 mappings in the foreground instead of the map2 service, then restart the service.
#
#   ./run.sh              # pc.py
#   ./run.sh proart       # another host file
#   MAPPINGS_LOG=debug ./run.sh
#   RUN_SECONDS=10 ./run.sh   # stop after 10 s (Ctrl+C-style, so held keys are released); see test.sh
#
# The environment comes from shell.nix (map2 3.x built from ~/project/map2 master + the app deps).
set -u

# the mappings dir, wherever it lives and however this is called (other cwd, via a symlink)
DIR="$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"
HOST="${1:-pc}"

if [ ! -f "$DIR/$HOST.py" ]; then
    echo "no such host file: $DIR/$HOST.py" >&2
    exit 1
fi

# cached-nix-shell skips evaluation when nothing changed (it tracks the map2 ref, so a new map2
# commit still rebuilds); plain nix-shell otherwise
NIX_SHELL=nix-shell
command -v cached-nix-shell >/dev/null && NIX_SHELL=cached-nix-shell

# build (or rebuild after a new map2 commit) before the service goes down
"$NIX_SHELL" "$DIR/shell.nix" --run true || exit 1

restart() {
    trap - EXIT INT TERM
    systemctl --user restart map2
}

systemctl --user stop map2 || exit 1
trap restart EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

cd "$DIR"
CMD="python $(printf %q "$DIR/$HOST.py")"
if [ -n "${RUN_SECONDS:-}" ]; then
    # SIGINT like Ctrl+C (map2 cleans up); killed if still running 5 s later
    CMD="timeout -s INT -k 5 $(printf %q "$RUN_SECONDS") $CMD"
fi
"$NIX_SHELL" "$DIR/shell.nix" --run "exec $CMD"
STATUS=$?
[ "$STATUS" -eq 124 ] && STATUS=0  # stopped by the time limit, as intended
exit "$STATUS"
