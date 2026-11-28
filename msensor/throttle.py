# SPDX-License-Identifier: LGPL-3.0-or-later
"""A timed rate limit of one producer (an msensor or an ALPIDE plane) within the current run.

The operator command ``session_control.sh NAME throttle PRODUCER --factor F SECONDS``
leaves a request file; the msensor producer or the virtual ALPIDE board reads it.
While throttled the device keeps reading the stimulus source, so the source and
the other producers keep their pace, but it sends the run time only ``F`` times
as fast as the wall clock, about ``F`` times its usual event rate. The events it
has not sent are kept and sent after the throttle, in order, as after a stall.
"""
import json
import time

from msensor.stall import _write, submit as _submit

# The backlog of a throttle, SECONDS * (1 - FACTOR), stays within the limit of a
# stall, which keeps the source within its 200 s lead over the slowest participant.
MAX_BACKLOG_SECONDS = 120
MAX_SECONDS = 3600


def directory(root):
    from pathlib import Path
    return Path(root) / 'throttle'


def check(seconds, factor):
    """None when a throttle request is acceptable, otherwise the reason."""
    if not 0 < factor < 1:
        return 'FACTOR must be above 0 and below 1'
    if not 0 < seconds <= MAX_SECONDS:
        return f'SECONDS must be above 0 and at most {MAX_SECONDS}'
    if seconds * (1 - factor) > MAX_BACKLOG_SECONDS:
        return (f'SECONDS x (1 - FACTOR) must be at most {MAX_BACKLOG_SECONDS}; '
                f'with FACTOR {factor:g} at most {MAX_BACKLOG_SECONDS / (1 - factor):.0f} s')
    return None


class Throttle:
    """Producer side: read a request, report the state, give the rate factor."""

    def __init__(self, root, name, clock=time.monotonic):
        self.dir, self.name, self.clock = directory(root), name, clock
        self.request = self.dir / (name + '.request.json')
        self.state = self.dir / (name + '.state.json')
        self.until = None
        self.factor = None
        self.info = {}

    def reset(self):
        """At the start of a run: forget stale requests and states."""
        self.until = self.factor = None
        for path in (self.request, self.state):
            path.unlink(missing_ok=True)

    def _report(self, state, **extra):
        self.info = {**self.info, 'state': state, **extra}
        _write(self.state, self.info)

    def _end(self, reason, **extra):
        if self.until is not None:
            self.until = self.factor = None
            self._report('ended', reason=reason, ended_monotonic_ns=time.monotonic_ns(), **extra)

    def active(self, run):
        """The rate factor while throttled, otherwise None."""
        if self.until is not None and self.clock() >= self.until:
            self._end('elapsed')
        if not self.request.exists():
            return self.factor
        try:
            request = json.loads(self.request.read_text())
            self.request.unlink(missing_ok=True)
            seconds = float(request['seconds'])
            ident = request['id']
            factor = None if seconds == 0 else float(request['factor'])
            if (run is not None and request.get('run') != run) or (seconds != 0 and check(seconds, factor) is not None):
                raise ValueError('request does not apply to this run')
        except (OSError, ValueError, KeyError, TypeError):
            self.info = {'format': 1}
            self._report('rejected', reason='invalid request or other run')
            return self.factor
        if seconds == 0:
            if self.until is not None:
                self._end('cancelled', cancel_id=ident)
            else:
                self.info = {'format': 1, 'id': ident, 'run': run}
                self._report('rejected', reason='no throttle in progress')
        elif self.until is None:
            self.until = self.clock() + seconds
            self.factor = factor
            self.info = {'format': 1, 'id': ident, 'run': run, 'seconds': seconds, 'factor': factor,
                         'started_monotonic_ns': time.monotonic_ns()}
            self._report('active')
        return self.factor

    def finish(self):
        """At the end of a run."""
        self._end('run_ended')


def submit(root, name, seconds, factor, run, ident, wait=5.0):
    """Operator side: send a request and wait for the producer's answer."""
    return _submit(root, name, seconds, run, ident, wait, folder=directory(root), extra={'factor': factor})
