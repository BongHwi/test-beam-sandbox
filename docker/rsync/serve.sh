#!/bin/sh
# SPDX-License-Identifier: LGPL-3.0-or-later
# Start sshd for the read-only rsync endpoint. /etc/ssh/session-host-keys keeps the host key between containers
# when it is a volume; /tmp/session-keys.pub holds the public keys that may read.
set -eu
# The base image points LD_LIBRARY_PATH at conda; sshd and ssh-keygen use the Ubuntu libraries.
unset LD_LIBRARY_PATH
keys=/etc/ssh/session-host-keys/ssh_host_ed25519_key
[ -f "$keys" ] || ssh-keygen -q -t ed25519 -N '' -f "$keys"
[ -d /tmp/session-run ] || { echo 'no session directory is mounted at /tmp/session-run' >&2; exit 1; }
[ -s /tmp/session-keys.pub ] || { echo 'no public key was given' >&2; exit 1; }
# Every key may only run rrsync, read-only, inside the session directory.
grep -Ev '^[[:space:]]*(#|$)' /tmp/session-keys.pub | sed 's|^|command="/usr/bin/rrsync -ro /tmp/session-run",restrict |' \
  > /etc/ssh/session_authorized_keys
chmod 644 /etc/ssh/session_authorized_keys
printf 'Host key: %s\n' "$(ssh-keygen -l -f "$keys.pub")"
exec /usr/sbin/sshd -D -e -f /etc/ssh/session_sshd_config
