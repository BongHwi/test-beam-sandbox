# SPDX-License-Identifier: LGPL-3.0-or-later
FROM local/public-stack:native AS tmux
COPY docker/base/update-index.sh /tmp/update-index.sh
COPY docker/tmux/apt-build.lock docker/tmux/build.sh /tmp/tmux/
RUN bash /tmp/tmux/build.sh
FROM local/public-stack:native
COPY docker/base/update-index.sh /tmp/update-index.sh
RUN bash /tmp/update-index.sh && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends libevent-core-2.1-7=2.1.11-stable-1 htop=2.2.0-2build1 && rm -rf /var/lib/apt/lists/*
# tmux 3.4 from the pinned release tarball (docker/tmux/build.sh); Ubuntu 20.04 has only 3.0a, and the build dependencies stay in the build stage.
COPY --from=tmux /usr/local/bin/tmux /usr/local/bin/tmux
COPY --from=tmux /usr/local/share/man/man1/tmux.1 /usr/local/share/man/man1/tmux.1
COPY --from=tmux /usr/local/share/doc/tmux/COPYING /usr/local/share/doc/tmux/COPYING
RUN ! env -i /usr/bin/ldd /usr/local/bin/tmux | grep -q "not found" && test "$(tmux -V)" = "tmux 3.4"
# Same as docker/setup/Dockerfile: the public launcher's log and perf window programs.
RUN test -x /opt/eudaq/bin/euCliLogger && ln -s /opt/eudaq/bin /opt/eudaq-src/bin
RUN printf '#!/bin/sh\nunset LD_LIBRARY_PATH\nexec /usr/bin/htop "$@"\n' > /usr/local/bin/htop && chmod 755 /usr/local/bin/htop
COPY runcontrol/ITS3RunControl.patch runcontrol/ITS3start.patch /tmp/patches/
RUN cp /opt/eudaq-src/user/ITS3/python/ITS3RunControl.py /opt/eudaq-src/user/ITS3/python/ITS3RunControl.original.py && cd /opt/eudaq-src && git apply /tmp/patches/ITS3RunControl.patch && git apply /tmp/patches/ITS3start.patch
COPY runcontrol/hook.py /opt/eudaq-src/user/ITS3/python/hook.py
COPY msensor /opt/public-work/msensor
ENV PYTHONPATH=/opt/public-work:/opt/eudaq/lib:/opt/eudaq-src/user/ITS3/python
