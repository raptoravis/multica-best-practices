#!/usr/bin/env python3
"""Log in to public Multica Cloud and select a workspace explicitly."""
import argparse
import importlib.util
from pathlib import Path
import subprocess
import sys


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', required=True, help='Exact workspace slug')
    parser.add_argument('--cli-path', help='Native Multica CLI executable')
    args = parser.parse_args(argv)
    if not args.workspace.strip() or not args.workspace.isprintable():
        parser.error('workspace must be a nonempty printable slug')
    spec = importlib.util.spec_from_file_location('multica_login_launch', Path(__file__).resolve().parent / 'multica-sync/launch.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        cli = module.native_cli(args.cli_path)
        for command in (['config', 'set', 'server_url', 'https://api.multica.ai'],
                        ['config', 'set', 'app_url', 'https://multica.ai'], ['login'],
                        ['workspace', 'switch', args.workspace], ['auth', 'status']):
            result = subprocess.run([cli] + command)
            if result.returncode:
                print('login: CLI step failed; later steps stopped.', file=sys.stderr)
                return 1
        return 0
    except (module.LaunchError, OSError):
        print('login: Native CLI unavailable; supply --cli-path.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    sys.exit(main())
