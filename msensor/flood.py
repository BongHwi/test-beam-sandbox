# SPDX-License-Identifier: LGPL-3.0-or-later
"""Repeated error or warning lines of one msensor within the current run.

The operator command ``session_control.sh NAME error_flood PRODUCER SECONDS``
leaves a request file; the msensor producer reads it. While the flood lasts the
producer writes the given text as an EUDAQ error (or warning) line at a fixed
rate and reports it as its status message, while it stays connected and
``RUNNING`` and keeps sending its events, as a device that keeps reporting read
errors while its data still flows. The status message stays after the flood
until the public producer base replaces it at the end of the run.
"""
import json
import time

from msensor.stall import _write, submit as _submit

MAX_SECONDS = 7200
MIN_RATE = 0.1
MAX_RATE = 10.0
DEFAULT_RATE = 0.5
DEFAULT_MESSAGE = 'read error, retrying'
LEVELS = ('error', 'warn')
MAX_MESSAGE = 200


def directory(root):
    from pathlib import Path
    return Path(root) / 'error_flood'


def check(seconds, rate, level, message):
    """None when a flood request is acceptable, otherwise the reason."""
    if not 0 < seconds <= MAX_SECONDS:
        return f'SECONDS must be above 0 and at most {MAX_SECONDS}'
    if not MIN_RATE <= rate <= MAX_RATE:
        return f'RATE must be at least {MIN_RATE:g} and at most {MAX_RATE:g} lines per second'
    if level not in LEVELS:
        return 'LEVEL must be error or warn'
    if not isinstance(message, str) or not message.strip() or len(message) > MAX_MESSAGE or '\r' in message or '\n' in message:
        return f'MESSAGE must be 1 to {MAX_MESSAGE} characters on one line'
    return None


class Flood:
    """Producer side: read a request, report the state, say when a line is due."""

    def __init__(self, root, name, clock=time.monotonic):
        self.dir, self.name, self.clock = directory(root), name, clock
        self.request = self.dir / (name + '.request.json')
        self.state = self.dir / (name + '.state.json')
        self.until = None
        self.info = {}

    def reset(self):
        """At the start of a run: forget stale requests and states."""
        self.until = None
        for path in (self.request, self.state):
            path.unlink(missing_ok=True)

    def _report(self, state, **extra):
        self.info = {**self.info, 'state': state, **extra}
        _write(self.state, self.info)

    def _end(self, reason, **extra):
        if self.until is not None:
            self.until = None
            self._report('ended', reason=reason, lines=self.lines, ended_monotonic_ns=time.monotonic_ns(), **extra)

    def due(self, run):
        """(level, message) when a line is due now, otherwise None."""
        now = self.clock()
        if self.until is not None and now >= self.until:
            self._end('elapsed')
        if self.request.exists():
            self._read(run, now)
        if self.until is None or now < self.next:
            return None
        # A late loop does not send a burst of lines: the next one follows one period later.
        self.next = max(self.next + self.period, now)
        self.lines += 1
        return self.level, self.message

    def _read(self, run, now):
        try:
            request = json.loads(self.request.read_text())
            self.request.unlink(missing_ok=True)
            seconds = float(request['seconds'])
            ident = request['id']
            if run is not None and request.get('run') != run:
                raise ValueError('request does not apply to this run')
            if seconds != 0:
                rate, level, message = float(request['rate']), request['level'], request['message']
                if check(seconds, rate, level, message) is not None:
                    raise ValueError('invalid request')
        except (OSError, ValueError, KeyError, TypeError):
            # During a flood the state of the flood stays; the request is dropped.
            if self.until is None:
                self.info = {'format': 1}
                self._report('rejected', reason='invalid request or other run')
            return
        if seconds == 0:
            if self.until is not None:
                self._end('cancelled', cancel_id=ident)
            else:
                self.info = {'format': 1, 'id': ident, 'run': run}
                self._report('rejected', reason='no error flood in progress')
        elif self.until is None:
            self.until = now + seconds
            self.period, self.level, self.message = 1 / rate, level, message
            self.next, self.lines = now, 0
            self.info = {'format': 1, 'id': ident, 'run': run, 'seconds': seconds, 'rate': rate,
                         'level': level, 'message': message, 'started_monotonic_ns': time.monotonic_ns()}
            self._report('active')
        # A start request during a flood is dropped and the state stays as it is.

    def finish(self):
        """At the end of a run."""
        self._end('run_ended')


def submit(root, name, seconds, rate, level, message, run, ident, wait=5.0):
    """Operator side: send a request and wait for the producer's answer."""
    return _submit(root, name, seconds, run, ident, wait, folder=directory(root),
                   extra={'rate': rate, 'level': level, 'message': message})
