#!/usr/bin/env bash
# Like run.sh, but the mappings only run for 10 seconds before the service comes back.
#
#   ./test.sh [host]
#   RUN_SECONDS=30 ./test.sh   # another duration
exec env RUN_SECONDS="${RUN_SECONDS:-10}" "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/run.sh" "$@"
