#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-3.0-or-later
# Align the session's analysis geometry; --save FILE keeps the result for later sessions (start with --alignment FILE).
set -euo pipefail
usage() { echo "usage: $0 CONTAINER [--run NUMBER] [--save FILE]" >&2
         echo "       $0 --session-dir DIR|VOLUME [--out DIR] [--run NUMBER] [--save FILE] [--image IMAGE]" >&2; exit 2; }
[[ $# -ge 1 ]] || usage
if [[ "$1" == --session-dir ]]; then
  # Alignment of a session directory outside its session container, e.g. an rsync copy on a QA computer.
  session=${2:?missing session directory}; shift 2
  out=''; run=''; save=''; image='local/public-session:native'
  while (($#)); do
    case "$1" in
      --out) out=${2:?missing directory}; shift 2 ;;
      --run) run=${2:?missing run number}; shift 2 ;;
      --save) save=${2:?missing file}; shift 2 ;;
      --image) image=${2:?missing image tag}; shift 2 ;;
      *) usage ;;
    esac
  done
  if [[ -z "$out" ]]; then
    # Default: beside the copied directory, or ./NAME-qa for a volume.
    if [[ -d "$session" && ( "$session" == */* || "$session" == .* ) ]]; then out="$(cd "$session" && pwd)-qa"; else out="./$session-qa"; fi
  fi
  source "$(dirname "$0")/lib/outside.sh"
  arguments=(session_setup.align)
  if [[ -n "$run" ]]; then arguments+=(--run "$run"); fi
  run_outside "$session" "$out" "$image" "${arguments[@]}"
  if [[ -n "$save" ]]; then
    cp "$out/alignment/alignment.json" "$save"
    printf 'Saved the alignment to %s\n' "$save"
  fi
  exit 0
fi
name=$1; shift
run=''; save=''
while (($#)); do
  case "$1" in
    --run) run=${2:?missing run number}; shift 2 ;;
    --save) save=${2:?missing file}; shift 2 ;;
    *) usage ;;
  esac
done
if [[ -n "$run" ]]; then
  docker exec "$name" python -m session_setup.align --run "$run"
else
  docker exec "$name" python -m session_setup.align
fi
if [[ -n "$save" ]]; then
  docker cp "$name:/tmp/session-run/alignment/alignment.json" "$save" >/dev/null
  printf 'Saved the alignment to %s\n' "$save"
fi
