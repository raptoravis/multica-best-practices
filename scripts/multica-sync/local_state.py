"""Repository-local state paths and guarded, explicit write-time migration."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import stat
import uuid

ROOT = Path(__file__).resolve().parents[2]


class LocalStateError(ValueError):
    """Fixed diagnostics only; never include local configuration values."""


def check(path, root):
    """Verify absolute containment and reject linked ancestors, even on Windows."""
    path, root = Path(os.path.abspath(path)), Path(os.path.abspath(root))
    if not path.is_relative_to(root):
        raise LocalStateError('Local state must remain inside the template repository.')
    for current in (path,) + tuple(path.parents):
        try:
            info = current.lstat()
        except FileNotFoundError:
            info = None
        if info and (stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400):
            raise LocalStateError('Linked local state paths are refused.')
        if current == root:
            break
    if not path.resolve().is_relative_to(root.resolve()):
        raise LocalStateError('Local state must remain inside the template repository.')


def read_path(current, legacy, root=ROOT):
    """No writes, directory creation or migration during discovery/preview."""
    check(current, root)
    check(legacy, root)
    if current.exists() and legacy.exists():
        if not current.is_file() or not legacy.is_file():
            raise LocalStateError('Both current and legacy state directories exist; reconcile them first.')
        a, b = current.read_bytes(), legacy.read_bytes()
        if a != b:
            try:
                equal = json.loads(a.decode('utf-8-sig')) == json.loads(b.decode('utf-8-sig'))
            except (ValueError, UnicodeError):
                equal = False
            if not equal:
                raise LocalStateError('Current and legacy local configurations conflict; reconcile them first.')
    return current if current.exists() or not legacy.exists() else legacy


def migrate_file(current, legacy, root=ROOT):
    """Save an ignored replacement before retiring an unchanged legacy file."""
    source = read_path(current, legacy, root)
    if not legacy.exists():
        return current
    import setup_wizard as setup
    setup.safe_target(current, root)
    setup.safe_target(legacy, root)
    original = legacy.read_bytes()
    if source == legacy:
        current.parent.mkdir(parents=True, exist_ok=True)
        temporary = current.with_name(current.stem + '-migration-' + uuid.uuid4().hex + '.local.json')
        setup.safe_target(temporary, root)
        try:
            descriptor = os.open(str(temporary), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, 'wb') as stream:
                stream.write(original)
                stream.flush()
                os.fsync(stream.fileno())
            setup.safe_target(current, root)
            if current.exists() or legacy.read_bytes() != original:
                raise LocalStateError('Legacy local configuration changed during migration; data was retained.')
            os.replace(temporary, current)
        finally:
            if temporary.exists():
                temporary.unlink()
    if legacy.read_bytes() != original:
        raise LocalStateError('Legacy local configuration changed during migration; data was retained.')
    legacy.unlink()
    return current


def migrate_directory(current, legacy, root=ROOT):
    """Atomically relocate an inactive tree after checking every descendant."""
    check(current, root)
    check(legacy, root)
    if not legacy.exists():
        return current
    if current.exists():
        raise LocalStateError('Both current and legacy state directories exist; reconcile them first.')
    for path in legacy.rglob('*'):
        check(path, root)
    import setup_wizard as setup
    setup.safe_target(current / 'migration.local.json', root)
    setup.safe_target(legacy / 'migration.local.json', root)
    current.parent.mkdir(parents=True, exist_ok=True)
    # Both resolved absolute targets are inside root and contain no links.
    # This rename never recursively deletes or merges either tree.
    legacy.rename(current)
    return current


def migrate_bridge(current, legacy, root=ROOT):
    """Retire a stopped legacy bridge config together with its state and logs."""
    read_path(current, legacy, root)
    old_runtime, new_runtime = legacy.with_suffix('.runtime'), current.with_suffix('.runtime')
    if old_runtime.exists() and new_runtime.exists():
        raise LocalStateError('Both current and legacy state directories exist; reconcile them first.')
    if legacy.exists():
        import setup_wizard as setup
        setup.read_object(legacy)  # Refuse corrupt config before relocating its mappings.
        setup.safe_target(current, root)
        setup.safe_target(legacy, root)
    moved = False
    if old_runtime.exists():
        import setup_wizard as setup
        bridge = setup.load_bridge_module(root)
        for name in ('start.lock', 'process.lock'):
            setup.safe_target(old_runtime / name, root)
        try:
            with bridge.Lock(old_runtime / 'start.lock'), bridge.Lock(old_runtime / 'process.lock'):
                # Block an active worker/startup before any migration writes.
                pass
        except bridge.BridgeError:
            raise LocalStateError('Stop the legacy bridge before migrating local configuration.') from None
        migrate_directory(new_runtime, old_runtime, root)
        moved = True
    try:
        migrate_file(current, legacy, root)
    except Exception:
        if moved and not current.exists() and not old_runtime.exists():
            migrate_directory(old_runtime, new_runtime, root)
        raise
    return current


def migrate_intake(current, legacy, root=ROOT):
    if legacy.exists():
        import setup_wizard as setup
        bridge = setup.load_bridge_module(root)
        try:
            with ExitStack() as stack:
                for path in legacy.glob('*.runtime/lock.local.json'):
                    check(path, root)
                    stack.enter_context(bridge.Lock(path))
        except bridge.BridgeError:
            raise LocalStateError('Wait for active Issue intake before migrating recovery data.') from None
    return migrate_directory(current, legacy, root)
