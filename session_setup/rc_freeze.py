# SPDX-License-Identifier: LGPL-3.0-or-later
"""Freeze the RunControl process of the session for a limited time.

``session_control.sh NAME rc-freeze SECONDS`` stops the RunControl process with
SIGSTOP, as a RunControl that no longer answers; a detached timer in the
container continues it with SIGCONT after SECONDS, and ``rc-freeze cancel``
continues it at once. Nothing else is signalled or told: the producers, the
collector, the session source and the beam keep running. RunControl cannot
record its own freeze, so the command writes the history line before the signal.
"""
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

MAX_SECONDS = 1800


def directory(root):
    return Path(root) / 'rc-freeze'


def _write(path, data):
    temporary = path.with_name('.' + path.name + '.tmp')
    temporary.write_text(json.dumps(data, separators=(',', ':')) + '\n')
    os.replace(temporary, path)


def _stat(pid):
    """(state letter, start time in clock ticks) of a process, or None."""
    try:
        fields = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
        return fields[0], int(fields[19])
    except (OSError, IndexError, ValueError):
        return None


def find(root):
    """(pid, start time) of each RunControl of this session (the one writing its status file)."""
    status = str(Path(root) / 'status.json')
    found = []
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit() or int(proc.name) == os.getpid():
            continue
        pid = int(proc.name)
        before = _stat(pid)
        try:
            cmd = (proc / 'cmdline').read_bytes().decode(errors='replace').split('\0')
        except OSError:
            continue
        # The start time read around the command line makes sure both belong to one process.
        if before is None or _stat(pid) != before:
            continue
        if any(os.path.basename(c) == 'ITS3RunControl.py' for c in cmd) and \
                any(cmd[i] == '--status-file' and cmd[i + 1] == status for i in range(len(cmd) - 1)):
            found.append((pid, before[1]))
    return found


class _Locked:
    def __init__(self, root):
        self.dir = directory(root)
        self.dir.mkdir(exist_ok=True)
        self.state = self.dir / 'state.json'

    def __enter__(self):
        self.lock = (self.dir / 'lock').open('a+')
        fcntl.flock(self.lock, fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        fcntl.flock(self.lock, fcntl.LOCK_UN)
        self.lock.close()

    def read(self):
        try:
            return json.loads(self.state.read_text())
        except (OSError, ValueError):
            return {}

    def write(self, data):
        _write(self.state, data)


def _resume(record):
    """Send SIGCONT to the frozen process if it is still the same process; True if sent."""
    pid = record['pid']
    current = _stat(pid)
    if current is None or current[1] != record['starttime']:
        return False
    try:
        os.kill(pid, signal.SIGCONT)
    except ProcessLookupError:
        return False
    return True


def freeze(root, seconds, ident, before_signal):
    """Freeze RunControl; returns (record, None) or (None, reason).

    before_signal(record) is called after every check and before SIGSTOP."""
    with _Locked(root) as locked:
        previous = locked.read()
        if previous.get('state') == 'active':
            return None, f'RunControl is already frozen (id {previous["id"]})'
        found = find(root)
        if not found:
            return None, 'RunControl is not running'
        if len(found) > 1:
            return None, 'more than one RunControl process: ' + ', '.join(str(pid) for pid, _ in found)
        pid, starttime = found[0]
        current = _stat(pid)
        if current is None or current[1] != starttime:
            return None, 'RunControl is not running'
        if current[0] == 'T':
            return None, 'RunControl is already stopped'
        now = time.monotonic_ns()
        record = {'format': 1, 'id': ident, 'pid': pid, 'starttime': starttime, 'seconds': seconds,
                  'started_monotonic_ns': now, 'until_monotonic_ns': now + int(seconds * 1e9), 'state': 'active'}
        # The timer starts first, so no freeze is left without one; it waits for this lock and
        # outlives this command: its own session, no terminal, no pipes.
        try:
            timer = subprocess.Popen([sys.executable, '-m', 'session_setup.rc_freeze', str(root), ident],
                                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                     start_new_session=True, close_fds=True)
        except OSError as exc:
            return None, f'the timer could not be started ({exc})'
        record['timer_pid'] = timer.pid
        record['timer_starttime'] = (_stat(timer.pid) or (None, None))[1]
        before_signal(record)
        locked.write(record)
        try:
            os.kill(pid, signal.SIGSTOP)
        except ProcessLookupError:
            record.update(state='ended', reason='not_running', resumed=False, ended_monotonic_ns=time.monotonic_ns())
            locked.write(record)
            return None, 'RunControl ended before it could be frozen'
    return record, None


def end(root, reason, ident=None, **extra):
    """Continue a frozen RunControl; the ended record, or None if no freeze is active (or not this id)."""
    with _Locked(root) as locked:
        record = locked.read()
        if record.get('state') != 'active' or (ident is not None and record.get('id') != ident):
            return None
        record.update(state='ended', reason=reason, resumed=_resume(record),
                      ended_monotonic_ns=time.monotonic_ns(), **extra)
        locked.write(record)
    timer = record.get('timer_pid')
    if reason != 'elapsed' and timer and (_stat(timer) or (None, None))[1] == record.get('timer_starttime'):
        try:
            os.kill(record['timer_pid'], signal.SIGTERM)
        except ProcessLookupError:
            pass
    return record


def expire(root):
    """End a freeze whose time is over although its timer did not end it (the timer died)."""
    state = directory(root) / 'state.json'
    try:
        record = json.loads(state.read_text())
    except (OSError, ValueError):
        return None
    if record.get('state') == 'active' and time.monotonic_ns() >= record.get('until_monotonic_ns', 0):
        return end(root, 'elapsed', record.get('id'))
    return None


def _timer(root, ident):
    with _Locked(root) as locked:
        record = locked.read()
    if record.get('id') != ident or record.get('state') != 'active':
        return
    while True:
        left = (record['until_monotonic_ns'] - time.monotonic_ns()) / 1e9
        if left <= 0:
            break
        time.sleep(min(left, 1.0))
    end(root, 'elapsed', ident)


if __name__ == '__main__':
    _timer(sys.argv[1], sys.argv[2])
