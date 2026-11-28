# SPDX-License-Identifier: LGPL-3.0-or-later
"""An armed configure fault of one msensor.

The operator command ``session_control.sh NAME fault PRODUCER error|hang`` leaves
a file; the next configure of that producer consumes it. ``error`` makes the
configure fail with a message, as when a readout link drops during configure;
``hang`` makes the configure never return. The run that is in progress is not
changed: the fault applies only when RunControl configures the next run.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time

MODES = ('error', 'hang')
DEFAULT_MESSAGE = 'USB transfer error during configure'


def directory(root):
    return Path(root) / 'fault'


def _write(path, data):
    temporary = path.with_name('.' + path.name + '.tmp')
    temporary.write_text(json.dumps(data, separators=(',', ':')) + '\n')
    os.replace(temporary, path)


def arm(root, name, mode, ident, message=None):
    """Operator side: arm a fault for the next configure; returns the armed record."""
    if mode not in MODES:
        raise ValueError('invalid fault mode')
    folder = directory(root)
    folder.mkdir(exist_ok=True)
    record = {'format': 1, 'id': ident, 'producer': name, 'mode': mode,
              'armed_utc': datetime.now(timezone.utc).isoformat()}
    if mode == 'error':
        record['message'] = message or DEFAULT_MESSAGE
    _write(folder / (name + '.armed.json'), record)
    return record


def cancel(root, name):
    """Operator side: disarm; returns the record that was armed, or None."""
    # Take the file away first, as consume does, so a configure cannot use it after this.
    path = directory(root) / (name + '.armed.json')
    taken = directory(root) / ('.' + name + '.cancelling')
    try:
        os.replace(path, taken)
    except OSError:
        return None
    try:
        record = json.loads(taken.read_text())
    except (OSError, ValueError):
        record = None
    taken.unlink(missing_ok=True)
    return record


def listing(root):
    """The armed faults and the last consumed fault of each producer."""
    folder = directory(root)
    out = []
    for path in sorted(folder.glob('*.json')) if folder.is_dir() else ():
        try:
            out.append(json.loads(path.read_text()))
        except (OSError, ValueError):
            continue
    return out


def consume(root, name):
    """Producer side, at configure: take an armed fault and record it; returns it or None."""
    folder = directory(root)
    armed = folder / (name + '.armed.json')
    taken = folder / ('.' + name + '.taking')
    try:
        os.replace(armed, taken)
    except OSError:
        return None
    try:
        record = json.loads(taken.read_text())
    except (OSError, ValueError):
        taken.unlink(missing_ok=True)
        return None
    taken.unlink(missing_ok=True)
    if record.get('mode') not in MODES:
        return None
    record.update(state='consumed', consumed_utc=datetime.now(timezone.utc).isoformat(),
                  consumed_monotonic_ns=time.monotonic_ns())
    _write(folder / (name + '.state.json'), record)
    return record
