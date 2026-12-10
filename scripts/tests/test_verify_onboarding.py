"""Pinned acceptance downloads are test assets, independent of production minimums."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_onboarding as verify


class DownloadTests(unittest.TestCase):
    def test_explicit_versions_use_their_own_url_and_checksum(self):
        archive = io.BytesIO()
        payload = b'fake native acceptance binary'
        with tarfile.open(fileobj=archive, mode='w:gz') as output:
            entry = tarfile.TarInfo('multica')
            entry.size = len(payload)
            output.addfile(entry, io.BytesIO(payload))
        data = archive.getvalue()
        digest = hashlib.sha256(data).hexdigest()
        for version in ('0.14.0', '0.14.1'):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as folder, \
                    patch.object(verify.platform, 'system', return_value='Linux'), \
                    patch.object(verify.platform, 'machine', return_value='x86_64'), \
                    patch.dict(verify.ARCHIVES, {version: {('Linux', 'x86_64'): ('linux-amd64', digest)}}), \
                    patch.object(verify, 'urlopen', return_value=io.BytesIO(data)) as request:
                target = verify.download_cli(Path(folder), version)
                self.assertEqual(target.read_bytes(), payload)
                self.assertIn('/v' + version + '/multica-cli-' + version + '-linux-amd64.tar.gz',
                              request.call_args.args[0].full_url)
        with tempfile.TemporaryDirectory() as folder, \
                patch.object(verify.platform, 'system', return_value='Linux'), \
                patch.object(verify.platform, 'machine', return_value='x86_64'), \
                patch.object(verify, 'urlopen', return_value=io.BytesIO(data)), \
                self.assertRaises(RuntimeError):
            verify.download_cli(Path(folder), '0.14.1')

    def test_asset_choices_and_default_remain_explicit(self):
        output = io.StringIO()
        with patch.object(sys, 'argv', ['verify_onboarding.py', '--help']), \
                contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as result:
            verify.main()
        self.assertEqual(result.exception.code, 0)
        self.assertIn('--cli-version {0.14.0,0.14.1}', output.getvalue())
        self.assertIn('default: 0.14.0', ' '.join(output.getvalue().split()))
        self.assertEqual(set(verify.ARCHIVES), {'0.14.0', '0.14.1'})


class VersionTests(unittest.TestCase):
    def test_multiline_native_versions_validate_and_retain_full_evidence(self):
        for external, selected, actual in ((False, '0.14.0', '0.14.0'),
                                            (False, '0.14.1', '0.14.1'),
                                            (True, '0.14.0', '0.15.0'),
                                            (True, '0.14.1', '1.0.0')):
            with self.subTest(external=external, selected=selected, actual=actual), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                binary = root/'native-multica'
                binary.write_bytes(b'fake fixture executable')
                target = root/'report.json'
                text = 'multica %s (commit: abc123, built: 2026-12-04T00:00:00Z)\ngo1.25.0 linux/amd64\n' % actual
                args = ['verify_onboarding.py', '--cli-version', selected, '--output', str(target)]
                if external:
                    args += ['--cli-path', str(binary)]
                with patch.object(sys, 'argv', args), patch.object(verify.platform, 'system', return_value='Linux'), \
                        patch.object(verify.subprocess, 'check_output', side_effect=[b'fixture-revision', text.encode()]), \
                        patch.object(verify, 'download_cli', return_value=binary) as download, \
                        patch.object(verify, 'verify_case', return_value={}) as cases, \
                        patch.object(verify, 'verify_auth_recovery', return_value={}), \
                        contextlib.redirect_stdout(io.StringIO()):
                    verify.main()
                self.assertEqual(json.loads(target.read_text(encoding='utf-8'))['cli_version'], text.strip())
                self.assertEqual(cases.call_count, 2)
                if external:
                    download.assert_not_called()
                else:
                    self.assertEqual(download.call_args.args[1], selected)

    def test_version_mismatch_floor_and_malformed_outputs_still_reject(self):
        for text, asset in (('multica 0.14.1 (commit: abc, built: today)\ngo1.25.0 linux/amd64', '0.14.0'),
                            ('multica 0.14.0 (commit: abc)\ngo1.25.0 linux/amd64', '0.14.1'),
                            ('multica 0.14.1-rc.1\ngo1.25.0 linux/amd64', '0.14.1'),
                            ('multica 0.13.9\ngo1.25.0 linux/amd64', None),
                            ('multica v0.14.0-rc.1+fixture\ngo1.25.0 linux/amd64', None),
                            ('malformed output', None), ('', None)):
            with self.subTest(text=text, asset=asset), self.assertRaises(RuntimeError):
                verify.validate_cli_version(text, asset)
        verify.validate_cli_version('multica v0.14.0+fixture\ngo1.25.0 linux/amd64', '0.14.0')
        verify.validate_cli_version('multica 0.14.1-rc.1+fixture\ngo1.25.0 linux/amd64')


if __name__ == '__main__':
    unittest.main()
