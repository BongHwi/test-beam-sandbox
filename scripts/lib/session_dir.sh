#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-3.0-or-later
# Source from another script. A session directory outside a container is a Docker volume NAME or a host directory
# (any value with a slash, e.g. ./out or /data/session); session_source prints the docker -v source for it.
session_source() {
  local value=$1
  if [[ "$value" == */* || "$value" == .* || "$value" == "~"* ]]; then
    mkdir -p "$value" || return 1
    (cd "$value" && pwd)
  elif [[ "$value" =~ ^[A-Za-z0-9][A-Za-z0-9_.-]*$ ]]; then
    printf '%s\n' "$value"
  else
    echo "not a volume name or a directory with a slash: $value" >&2; return 2
  fi
}
# Succeeds when the source holds no files yet; a volume that does not exist yet counts as empty.
session_source_empty() {
  local source=$1 image=$2
  if [[ "$source" == /* ]]; then
    [[ -z "$(ls -A "$source")" ]]
  elif docker volume inspect "$source" >/dev/null 2>&1; then
    docker run --rm --network none --entrypoint sh -v "$source:/x:ro" "$image" -c '[ -z "$(ls -A /x)" ]'
  fi
}
