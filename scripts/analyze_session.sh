#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-3.0-or-later
# QA of a run. --page also starts the result page server and prints its address (in a terminal the page opens in a
# browser unless --no-browser is given).
set -euo pipefail
usage() { echo "usage: $0 CONTAINER [--run NUMBER | --list] [--page [--no-browser]]" >&2
         echo "       $0 --session-dir DIR|VOLUME [--out DIR] [--run NUMBER | --list] [--alignment FILE] [--image IMAGE]" >&2; exit 2; }
[[ $# -ge 1 ]] || usage
if [[ "$1" == --session-dir ]]; then
  # QA of a session directory outside its session container, e.g. an rsync copy on a QA computer.
  session=${2:?missing session directory}; shift 2
  out=''; run=''; list=0; alignment=''; image='local/public-session:native'
  while (($#)); do
    case "$1" in
      --out) out=${2:?missing directory}; shift 2 ;;
      --run) run=${2:?missing run number}; shift 2 ;;
      --list) list=1; shift ;;
      --alignment) alignment=${2:?missing alignment file}; shift 2 ;;
      --image) image=${2:?missing image tag}; shift 2 ;;
      *) usage ;;
    esac
  done
  if [[ $list == 1 && -n "$run" ]]; then usage; fi
  if [[ -z "$out" ]]; then
    # Default: beside the copied directory, or ./NAME-qa for a volume.
    if [[ -d "$session" && ( "$session" == */* || "$session" == .* ) ]]; then out="$(cd "$session" && pwd)-qa"; else out="./$session-qa"; fi
  fi
  if [[ -n "$alignment" ]]; then
    [[ -f "$alignment" ]] || { echo "alignment file is missing: $alignment" >&2; exit 2; }
    mkdir -p "$out/alignment" && cp "$alignment" "$out/alignment/alignment.json"
  fi
  source "$(dirname "$0")/lib/outside.sh"
  arguments=(session_setup.analyze)
  if [[ $list == 1 ]]; then arguments+=(--list); fi
  if [[ -n "$run" ]]; then arguments+=(--run "$run"); fi
  code=0; run_outside "$session" "$out" "$image" "${arguments[@]}" || code=$?
  if [[ $list == 0 && -d "$out/qa" ]]; then printf 'QA results: %s/qa\n' "$(cd "$out" && pwd)"; fi
  exit "$code"
fi
name=$1; shift
browser=1; page=0; list=0; run=''
while (($#)); do
  case "$1" in
    --no-browser) browser=0; shift ;;
    --page) page=1; shift ;;
    --list) list=1; shift ;;
    --run) run=${2:?missing run number}; shift 2 ;;
    *) usage ;;
  esac
done
if [[ $list == 1 && -n "$run" ]]; then usage; fi
if [[ $list == 1 ]]; then
  exec docker exec "$name" python -m session_setup.analyze --list
fi
code=0
if [[ -n "$run" ]]; then
  docker exec "$name" python -m session_setup.analyze --run "$run" || code=$?
else
  docker exec "$name" python -m session_setup.analyze || code=$?
fi
if [[ $page == 1 ]]; then
  open_args=(open "$name")
  if [[ $browser == 0 || ! -t 1 ]]; then open_args+=(--no-browser); fi
  (cd "$(dirname "$0")/.." && python3 -m session_setup.webpage "${open_args[@]}") || true
fi
exit "$code"
