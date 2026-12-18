"""Nonblocking OS lock for one installation's administrative writes."""

import json
import os
import hashlib
import tempfile
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def installation_lock(home, purpose="installation update"):
    home = Path(home).resolve()
    # Outside the cache so cleanup can delete its state directory on Windows.
    lock_root = Path(tempfile.gettempdir()) / "mtw-management-locks"
    lock_root.mkdir(parents=True, exist_ok=True)
    identity = hashlib.sha256(os.path.normcase(str(home)).encode()).hexdigest()
    path = lock_root / (identity + ".lock")
    if path.is_symlink():
        raise ValueError("Redirected installation management lock")
    stream = path.open("a+b")
    if not path.stat().st_size:
        stream.write(b" ")
        stream.flush()
    stream.seek(0)
    acquired = False
    try:
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            acquired = True
        except OSError as error:
            raise ValueError(f"Another administrator operation owns this installation: {path}. Wait for it to finish; do not retry apply concurrently.") from error
        stream.seek(1)
        stream.truncate()
        stream.write(json.dumps(dict(pid=os.getpid(), purpose=purpose)).encode())
        stream.flush()
        yield
    finally:
        if acquired:
            stream.seek(0)
            if os.name == "nt":
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
        stream.close()
