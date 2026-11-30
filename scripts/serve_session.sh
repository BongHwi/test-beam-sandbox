#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-3.0-or-later
# Serve the exported session directory of a session container read-only over rsync and ssh, for a QA computer.
# The session must have been started with --export. Only the given public keys may read, and only with rsync.
set -euo pipefail
usage() { echo "usage: $0 CONTAINER (--key PUBLIC_KEY_FILE [--port PORT] [--address ADDRESS] [--image IMAGE] | --stop)" >&2; exit 2; }
[[ $# -ge 1 ]] || usage
name=$1; shift
key=''; port=2222; address=0.0.0.0; image='local/public-session-rsync:native'; stop=0
while (($#)); do
  case "$1" in
    --key) key=${2:?missing public key file}; shift 2 ;;
    --port) port=${2:?missing port}; shift 2 ;;
    --address) address=${2:?missing address}; shift 2 ;;
    --image) image=${2:?missing image tag}; shift 2 ;;
    --stop) stop=1; shift ;;
    *) usage ;;
  esac
done
server="$name-rsync"
if [[ $stop == 1 ]]; then
  [[ -z "$key" ]] || usage
  docker rm -f "$server" >/dev/null 2>&1 && printf 'Stopped %s\n' "$server" || printf 'No endpoint %s was running\n' "$server"
  exit 0
fi
[[ -n "$key" ]] || usage
[[ -f "$key" ]] || { echo "public key file is missing: $key" >&2; exit 2; }
[[ "$port" =~ ^[0-9]+$ ]] && ((port >= 1 && port <= 65535)) || { echo 'port must be 1..65535' >&2; exit 2; }
if grep -Eq 'PRIVATE KEY' "$key"; then echo "$key holds a private key; give the .pub file" >&2; exit 2; fi
source "$(dirname "$0")/lib/native_arch.sh"
require_native_image "$image" || { echo "build the endpoint image first: scripts/build_session.sh --rsync" >&2; exit 1; }
mounted=$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/tmp/session-run"}}yes{{end}}{{end}}' "$name") || exit 1
[[ "$mounted" == yes ]] || { echo "$name keeps its session directory inside the container; start it with --export VOLUME|DIR" >&2; exit 1; }
# The host key stays in a volume, so a QA computer sees the same key after a new session.
docker volume create session-rsync-host-keys >/dev/null
docker create --name "$server" --volumes-from "$name:ro" -v session-rsync-host-keys:/etc/ssh/session-host-keys \
  -p "$address:$port:2222" "$image" >/dev/null
if ! docker cp "$key" "$server:/tmp/session-keys.pub" || ! docker start "$server" >/dev/null; then
  docker rm -f "$server" >/dev/null 2>&1 || true
  exit 1
fi
for _ in $(seq 50); do
  line=$(docker logs "$server" 2>&1 | grep -m1 '^Host key: ' || true)
  [[ -n "$line" ]] && break
  [[ $(docker inspect -f '{{.State.Running}}' "$server") == true ]] || break
  sleep 0.2
done
if [[ -z "$line" || $(docker inspect -f '{{.State.Running}}' "$server") != true ]]; then
  docker logs "$server" >&2; docker rm -f "$server" >/dev/null 2>&1 || true; exit 1
fi
printf 'Endpoint: %s (read-only, port %s)\n%s\n' "$server" "$port" "$line"
printf "On the QA computer: rsync -a --delete --exclude '*.sock' --exclude '*.ctl' -e 'ssh -p %s' session@THIS_HOST: ./session-copy/\n" "$port"
