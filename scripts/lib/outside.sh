#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-3.0-or-later
# Source from another script. run_outside SESSION_DIR OUT IMAGE MODULE ARGS... runs python -m MODULE in a new
# container without network, with SESSION_DIR (a copied session directory or a volume) mounted read-only at
# /session and OUT (a host directory) at /out.
run_outside() {
  local session=$1 out=$2 image=$3; shift 3
  source "$(dirname "${BASH_SOURCE[0]}")/session_dir.sh"
  source "$(dirname "${BASH_SOURCE[0]}")/native_arch.sh"
  require_native_image "$image" || return 1
  local source
  if [[ "$session" == */* || "$session" == .* ]]; then
    [[ -d "$session" ]] || { echo "session directory is missing: $session" >&2; return 2; }
    source=$(cd "$session" && pwd)
  else
    docker volume inspect "$session" >/dev/null 2>&1 || { echo "no volume named $session (give a directory with a slash, e.g. ./$session)" >&2; return 2; }
    source=$session
  fi
  mkdir -p "$out" || return 1
  out=$(cd "$out" && pwd)
  [[ "$source" != "$out" ]] || { echo '--out must differ from the session directory' >&2; return 2; }
  # The image's files need not be readable by other users, so the module runs as root; only the files it
  # writes are then given to the user who runs the command.
  docker run --rm --network none -v "$source:/session:ro" -v "$out:/out" -e OWNER="$(id -u):$(id -g)" "$image" \
    sh -c 'python -m "$@" --session-dir /session --out /out; code=$?
           for made in /out/qa /out/alignment /out/alignment-work /out/analysis /out/qa-geometry.conf /out/*-tiles-off.txt; do
             if [ -e "$made" ]; then chown -R "$OWNER" "$made"; fi
           done; exit $code' sh "$@"
}
