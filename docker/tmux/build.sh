#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-3.0-or-later
# Build the pinned tmux release into /usr/local in a build stage; the session images copy only the result.
set -Eeuo pipefail
version=3.4
sha256=551ab8dea0bf505c0ad6b7bb35ef567cdde0ccb84357df142c254f35a23e19aa
bash /tmp/update-index.sh
DEBIAN_FRONTEND=noninteractive xargs -r -a /tmp/tmux/apt-build.lock apt-get install -y --no-install-recommends
rm -rf /var/lib/apt/lists/*
mkdir -p /tmp/tmux/src
LD_LIBRARY_PATH= /usr/bin/curl -fsSLo /tmp/tmux/tmux.tar.gz "https://github.com/tmux/tmux/releases/download/${version}/tmux-${version}.tar.gz"
echo "${sha256}  /tmp/tmux/tmux.tar.gz" | sha256sum -c -
tar -xzf /tmp/tmux/tmux.tar.gz -C /tmp/tmux/src --strip-components=1
cd /tmp/tmux/src
# Build with Ubuntu's compiler, pkg-config and headers, not the conda toolchain. At run time the images' library path still puts /opt/conda/lib first, as for the apt tmux before.
env -i PATH=/usr/bin:/bin HOME=/tmp CC=/usr/bin/gcc ./configure --prefix=/usr/local
env -i PATH=/usr/bin:/bin HOME=/tmp make -j4
env -i PATH=/usr/bin:/bin HOME=/tmp make install
install -D -m 644 COPYING /usr/local/share/doc/tmux/COPYING
# COPYING is for information only; on glibc the binary also contains these BSD-3-Clause compat files, whose notices must be kept.
for f in compat/getopt.c compat/vis.c compat/unvis.c; do printf '%s:\n' "$f"; sed -n '1,/\*\//p' "$f"; echo; done > /usr/local/share/doc/tmux/LICENSE.compat
test "$(env -i /usr/local/bin/tmux -V)" = "tmux ${version}"
