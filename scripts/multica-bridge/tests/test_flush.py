"""Flush uses the existing worker and never starts a second remote writer."""
import contextlib
import io
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bridge


WORKER = r'''
import sys, time
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, sys.argv[1])
import bridge
runtime = Path(sys.argv[2])
_real_sleep = time.sleep
class FakeBridge:
    calls = 0
    def __init__(self, *args): pass
    def preflight(self): pass
    def invalidate_change_probe(self): (runtime / 'probe-invalidated').touch()
    def cycle(self):
        FakeBridge.calls += 1
        (runtime / ('cycle%d' % FakeBridge.calls)).touch()
        if FakeBridge.calls == 1 and sys.argv[3] == 'busy':
            while not (runtime / 'release').exists(): _real_sleep(.01)
        if FakeBridge.calls == 2: (runtime / 'stop').touch()
def _watched_sleep(seconds):
    if FakeBridge.calls == 1 and not (runtime / 'sleeping').exists():
        (runtime / 'sleeping').touch()
    _real_sleep(seconds)
bridge.time.sleep = _watched_sleep
bridge.Bridge = FakeBridge
bridge.CLI = lambda *args: None
bridge.worker(SimpleNamespace(mode='run', cli_path=None), runtime / 'config.json',
              {'poll_seconds': 3600, 'timeout_seconds': 1}, runtime)
'''


class FlushTests(unittest.TestCase):
    def wait_file(self, path, child):
        deadline = time.monotonic() + 5
        while not path.exists() and time.monotonic() < deadline:
            self.assertIsNone(child.poll(), 'worker exited early')
            time.sleep(.01)
        self.assertTrue(path.exists(), 'worker did not respond within 5 seconds')

    def test_flush_wakes_idle_worker_and_preserves_request_during_cycle(self):
        for mode in ('idle', 'busy'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                runtime = Path(directory)
                child = subprocess.Popen([sys.executable, '-B', '-c', WORKER,
                                          str(Path(bridge.__file__).parent), directory, mode],
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                         creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                try:
                    self.wait_file(runtime / 'cycle1', child)
                    if mode == 'idle':
                        self.wait_file(runtime / 'sleeping', child)
                    with contextlib.redirect_stdout(io.StringIO()):
                        bridge.flush(runtime)
                    if mode == 'busy':
                        self.assertFalse((runtime / 'cycle2').exists())
                        (runtime / 'release').touch()
                    self.wait_file(runtime / 'cycle2', child)
                    self.assertEqual(child.wait(timeout=5), 0)
                    self.assertFalse((runtime / 'cycle3').exists())
                    self.assertFalse((runtime / 'flush').exists())
                    self.assertTrue((runtime / 'probe-invalidated').exists())
                finally:
                    if child.poll() is None:
                        child.terminate()
                        child.wait(timeout=5)

    def test_flush_rejects_stopped_and_stopping_workers(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = Path(directory)
            with self.assertRaisesRegex(bridge.BridgeError, 'not running'):
                bridge.flush(runtime)
            with bridge.Lock(runtime / 'process.lock'):
                (runtime / 'stop').touch()
                with self.assertRaisesRegex(bridge.BridgeError, 'stopping'):
                    bridge.flush(runtime)
            self.assertFalse((runtime / 'flush').exists())


if __name__ == '__main__':
    unittest.main()
