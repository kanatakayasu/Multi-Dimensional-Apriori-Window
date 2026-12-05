"""Artifact I/O and summary statistics shared by experiment pipelines.

Keep serialized JSON stable: some historical writers include a final newline
and others do not. Frozen artifacts are never rewritten by these helpers.
"""

import hashlib
import json
from pathlib import Path
import statistics


def digest(path):
    """Return a file's SHA-256 without loading the whole artifact into memory."""
    sha = hashlib.sha256()
    with Path(path).open('rb') as source:
        for chunk in iter(lambda: source.read(1 << 20), b''):
            sha.update(chunk)
    return sha.hexdigest()


def write_json(path, data, *, trailing_newline=False):
    """Replace a UTF-8 JSON artifact only after successful serialization.

    The caller owns the destination directory. Non-finite numbers are rejected.
    As in the original runners, there must be only one writer per destination.
    """
    path = Path(path)
    text = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)
    if trailing_newline:
        text += '\n'
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(text, encoding='utf-8')
    temporary.replace(path)


def describe(values):
    """Summarize measured values with sample SD (zero for one observation)."""
    values = list(values)
    return dict(mean=statistics.mean(values), sd=statistics.stdev(values) if len(values) > 1 else 0,
                min=min(values), max=max(values), n=len(values)) if values else None
