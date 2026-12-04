"""Offline test support: executable POSIX shim or a Windows native argv proxy."""
import os
from pathlib import Path
import subprocess
import sys


def build_proxy(folder, windows_source, python_var, script_var, argv_var=None, references=()):
    folder = Path(folder)
    if os.name == 'nt':
        compiler = Path(os.environ['WINDIR']) / 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
        source = folder / 'Fake.cs'
        source.write_text(windows_source, encoding='utf-8')
        executable = folder / 'multica.exe'
        subprocess.run([str(compiler), '/nologo', '/codepage:65001'] +
                       ['/r:' + x for x in references] + ['/out:' + str(executable), str(source)],
                       check=True, capture_output=True)
    else:
        executable = folder / 'multica'
        source = ('#!' + sys.executable + '\nimport json, os, sys\n')
        if argv_var:
            source += 'os.environ[%r] = json.dumps(sys.argv[1:])\n' % argv_var
        source += 'os.execv(os.environ[%r], [os.environ[%r], os.environ[%r]] + sys.argv[1:])\n' % (
            python_var, python_var, script_var)
        executable.write_text(source, encoding='utf-8')
        executable.chmod(0o700)
    return executable
