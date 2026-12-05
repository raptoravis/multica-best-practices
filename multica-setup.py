#!/usr/bin/env python3
"""Cross-platform onboarding for development + bug-fix Squads, with sync guidance.

Preview is the read-only default; --mode run installs both Squads.
"""
import sys

if sys.version_info < (3, 9):
    sys.exit('Python 3.9+ is required.')

if __name__ == '__main__':
    sys.dont_write_bytecode = True
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent / 'scripts/multica-sync'))
    import setup_wizard
    # Cloud is an entry-point default, never a default in the sync library.
    sys.exit(setup_wizard.main(sys.argv[1:], default_api_url='https://api.multica.ai'))
