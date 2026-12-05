import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / '.agents/skills/multica-setup/scripts/align_context.py'
SPEC = importlib.util.spec_from_file_location('skill_align_context', SCRIPT)
align = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(align)


class AlignContextTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='multica-alignment-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / '产品 with spaces'
        self.root.mkdir()

    def payload(self, values=None, root=None, language='zh_CN'):
        values = values or {}
        return {'repos': [{'path': str(root or self.root), 'language': language,
                           'values': values, 'evidence': {key: 'fixture declaration' for key in values}}]}

    def complete(self):
        return {'layout': 'other', 'unit_test': 'python -m unittest discover -s checks',
                'ui_test_path': 'N/A: explicit non-UI project ownership',
                'api_test_path': 'N/A: explicit non-API project ownership'}

    def run_payload(self, payload, mode='run'):
        results = []
        align.apply(align.prepare(payload), mode, results)
        return results

    def test_preview_does_not_write_or_execute_product_commands(self):
        with mock.patch.object(align.context, 'write_completion', side_effect=AssertionError('write')):
            result = self.run_payload(self.payload(self.complete()), 'dry-run')
        self.assertTrue(result[0]['changed'])
        self.assertFalse(result[0]['written'])
        self.assertFalse((self.root / 'MULTICA.md').exists())

    def test_complete_then_repeat_preserves_bytes_in_both_languages(self):
        for language in ('zh_CN', 'en_US'):
            root = self.root / language
            root.mkdir()
            payload = self.payload(self.complete(), root, language)
            self.assertTrue(self.run_payload(payload)[0]['written'])
            target = root / 'MULTICA.md'
            content = target.read_bytes()
            self.assertEqual(self.run_payload(payload)[0]['context_status'], 'STATIC_OK')
            self.assertFalse(self.run_payload(payload)[0]['written'])
            self.assertEqual(target.read_bytes(), content)

    def test_unknown_required_facts_remain_pending(self):
        result = self.run_payload(self.payload())
        self.assertIn('unit_test', result[0]['required_pending'])
        content = (self.root / 'MULTICA.md').read_text(encoding='utf-8')
        self.assertIn('PENDING', content)
        self.assertNotIn('N/A:', content)

    def test_existing_concrete_value_cannot_be_overwritten(self):
        self.run_payload(self.payload(self.complete()))
        target = self.root / 'MULTICA.md'
        before = target.read_bytes()
        with self.assertRaises(align.AlignmentError):
            self.run_payload(self.payload({'unit_test': 'npm test'}))
        self.assertEqual(target.read_bytes(), before)

    def test_complete_pending_preserves_notes_bom_and_crlf(self):
        self.run_payload(self.payload())
        target = self.root / 'MULTICA.md'
        text = target.read_text(encoding='utf-8') + '\nUser note: preserve this.\n'
        target.write_bytes(b'\xef\xbb\xbf' + text.replace('\n', '\r\n').encode('utf-8'))
        self.run_payload(self.payload(self.complete()))
        content = target.read_bytes()
        self.assertTrue(content.startswith(b'\xef\xbb\xbf'))
        self.assertIn(b'\r\nUser note: preserve this.\r\n', content)

    def test_invalid_second_repo_prevents_first_write(self):
        other = self.root / 'second'
        other.mkdir()
        payload = self.payload(self.complete())
        payload['repos'] += self.payload({'unit_test': 'N/A: not configured'}, other)['repos']
        with self.assertRaises(align.context.SetupError):
            self.run_payload(payload)
        self.assertFalse((self.root / 'MULTICA.md').exists())

    def test_revision_change_before_apply_rejected(self):
        plans = align.prepare(self.payload(self.complete()))
        target = self.root / 'MULTICA.md'
        target.write_text('Concurrent owner created this.\n', encoding='utf-8')
        with self.assertRaises(align.context.SetupError):
            align.apply(plans, 'run', [])
        self.assertEqual(target.read_text(encoding='utf-8'), 'Concurrent owner created this.\n')

    def test_partial_multi_repo_failure_reports_completed_write(self):
        other = self.root / 'second'
        other.mkdir()
        payload = self.payload(self.complete())
        payload['repos'] += self.payload(self.complete(), other)['repos']
        plans = align.prepare(payload)
        original = align.context.write_completion

        def publish(plan):
            if plan['root'] == other:
                raise OSError('simulated failure')
            return original(plan)

        results = []
        with mock.patch.object(align.context, 'write_completion', side_effect=publish):
            with self.assertRaises(OSError):
                align.apply(plans, 'run', results)
        self.assertEqual([item['index'] for item in results], [1])
        self.assertTrue(results[0]['written'])
        self.assertTrue((self.root / 'MULTICA.md').is_file())
        self.assertFalse((other / 'MULTICA.md').exists())

    def test_missing_evidence_and_duplicate_target_rejected(self):
        payload = self.payload(self.complete())
        payload['repos'][0]['evidence'] = {}
        with self.assertRaises(align.AlignmentError):
            align.prepare(payload)
        payload = self.payload()
        payload['repos'] *= 2
        with self.assertRaises(align.AlignmentError):
            align.prepare(payload)

    def test_unsafe_path_and_template_target_rejected(self):
        with self.assertRaises(align.context.SetupError):
            align.prepare(self.payload({'ui_test_path': '../'}))
        with self.assertRaises(align.AlignmentError):
            align.prepare(self.payload(root=ROOT))

    def test_cli_error_does_not_echo_candidate_secret(self):
        secret = 'DO_NOT_ECHO_SECRET'
        source = Path(self.tmp.name) / 'answers.local.json'
        source.write_text(json.dumps(self.payload({'api_credentials': secret + '-invalid'})), encoding='utf-8')
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = align.main(['--answers-file', str(source)])
        self.assertEqual(code, 1)
        self.assertNotIn(secret, output.getvalue())
        self.assertFalse(json.loads(output.getvalue())['execution_ready'])

    def test_cli_defaults_to_readonly_and_omits_evidence_text(self):
        source = Path(self.tmp.name) / 'answers.local.json'
        source.write_text(json.dumps(self.payload(self.complete())), encoding='utf-8')
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(align.main(['--answers-file', str(source)]), 0)
        self.assertFalse((self.root / 'MULTICA.md').exists())
        self.assertNotIn('fixture declaration', output.getvalue())
        self.assertNotIn(self.complete()['unit_test'], output.getvalue())

    def test_answers_directory_rejected_without_reading(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(align.main(['--answers-file', str(self.root)]), 1)
        self.assertIn('regular JSON file', output.getvalue())


if __name__ == '__main__':
    unittest.main()
