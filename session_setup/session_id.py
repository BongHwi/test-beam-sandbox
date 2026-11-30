# SPDX-License-Identifier: LGPL-3.0-or-later
"""The id of a session: one per start, readable by people, kept in session.json of the session directory."""
from datetime import datetime, timezone
import json
from pathlib import Path
import secrets

FILENAME = 'session.json'


def create(root):
    """Write a new session.json: the start time in UTC and six random hexadecimal digits, e.g. 20261130T021200Z-1a2b3c."""
    now = datetime.now(timezone.utc)
    ident = now.strftime('%Y%m%dT%H%M%SZ') + '-' + secrets.token_hex(3)
    data = {'format': 1, 'session_id': ident, 'created_utc': now.isoformat()}
    path = Path(root) / FILENAME
    temporary = path.with_name('.' + FILENAME + '.tmp')
    temporary.write_text(json.dumps(data, indent=2) + '\n')
    temporary.replace(path)
    return ident


def read(root):
    """The session id of the session directory, or None when it has none (a session started before session ids)."""
    try:
        value = json.loads((Path(root) / FILENAME).read_text()).get('session_id')
    except (OSError, ValueError, AttributeError):
        return None
    return value if isinstance(value, str) else None
