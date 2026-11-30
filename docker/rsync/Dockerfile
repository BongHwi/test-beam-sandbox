# SPDX-License-Identifier: LGPL-3.0-or-later
# Read-only rsync endpoint for an exported session directory: sshd lets one account run only rrsync -ro.
ARG PUBLIC_BASE=local/public-session-base:native
FROM ${PUBLIC_BASE}
COPY docker/base/update-index.sh /tmp/update-index.sh
COPY docker/rsync/apt-packages.lock /tmp/rsync-apt.lock
RUN bash /tmp/update-index.sh && xargs -r -a /tmp/rsync-apt.lock apt-get install -y --no-install-recommends && \
    rm -rf /var/lib/apt/lists/* /etc/ssh/ssh_host_* && test -x /usr/bin/rrsync
# The rrsync of rsync 3.1.3 does not know --dirs, which the openrsync client of macOS sends; allow it, like its -d.
RUN grep -q "^  'no-implied-dirs' => 0,$" /usr/share/rsync/scripts/rrsync && \
    sed -i "s/^  'no-implied-dirs' => 0,$/  'dirs' => 0,\n  'no-implied-dirs' => 0,/" /usr/share/rsync/scripts/rrsync && \
    grep -q "^  'dirs' => 0,$" /usr/share/rsync/scripts/rrsync
RUN useradd --create-home --shell /bin/sh session && usermod -p '*' session && mkdir -p /run/sshd /etc/ssh/session-host-keys && chmod 700 /etc/ssh/session-host-keys
COPY docker/rsync/sshd_config /etc/ssh/session_sshd_config
COPY docker/rsync/serve.sh /usr/local/bin/session-rsync-serve
RUN chmod 644 /etc/ssh/session_sshd_config && chmod 755 /usr/local/bin/session-rsync-serve
EXPOSE 2222
ENTRYPOINT []
CMD ["/usr/local/bin/session-rsync-serve"]
