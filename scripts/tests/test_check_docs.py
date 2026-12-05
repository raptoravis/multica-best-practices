"""Regression checks for real documentation drift, without any live platform."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'check_docs.py'
SPEC = importlib.util.spec_from_file_location('check_docs', SCRIPT)
docs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(docs)


class DocumentationTests(unittest.TestCase):
    def test_links_detect_missing_targets_and_unicode_sections(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'entry.md').write_text(
                '[valid](guide.md#blocked先停再判)\n'
                '[old section](guide.md#blocked-先停再判)\n'
                '[old file](gone.md)\n'
                '[external](https://example.com/missing#remote)\n'
                '[placeholder](<PRODUCT_REPO>/MULTICA.md)\n', encoding='utf-8')
            (root / 'guide.md').write_text('## BLOCKED（先停再判）\n', encoding='utf-8')
            errors = docs.check_links(root, ['entry.md', 'guide.md'])
            self.assertEqual(len(errors), 2)
            self.assertIn('missing heading', errors[0])
            self.assertIn('missing link target', errors[1])

    def test_duplicate_headings_and_fenced_examples(self):
        anchors = docs.markdown_anchors('# Guide\n## `API` & UI\n## API & UI\n   ## Indented\n'
                                        '```markdown\n## Example\n```\n')
        self.assertIn('api--ui', anchors)
        self.assertIn('api--ui-1', anchors)
        self.assertIn('indented', anchors)
        self.assertNotIn('example', anchors)

    def test_duplicate_and_unordered_versions_fail(self):
        errors = docs.check_versions('## v0.0.67 - first\n## v0.0.67 - second\n'
                                     '## v0.0.68 - newer\n')
        self.assertEqual(len(errors), 2)
        self.assertEqual(docs.check_versions('## v0.0.69 - current\n## v0.0.68 - old\n'), [])

    def test_invalid_python_module_names_fail_offline(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'broken.py').write_text('from translated module import resolver\n', encoding='utf-8')
            (root / 'valid.py').write_text('from pathlib import Path\n', encoding='utf-8')
            errors = docs.check_python_files(root, ['broken.py', 'valid.py'])
            self.assertEqual(len(errors), 1)
            self.assertIn('broken.py:1', errors[0])

    def test_unknown_binding_and_stale_roster_are_detected(self):
        import json
        import shutil
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for folder in ('templates', 'docs'):
                shutil.copytree(docs.ROOT / folder, root / folder,
                                ignore=shutil.ignore_patterns('.env', '*.local.json', '__pycache__'))
            config = root / 'scripts/multica-sync/squad-bootstrap.example.json'
            config.parent.mkdir(parents=True)
            data = json.loads((docs.ROOT / config.relative_to(root)).read_text(encoding='utf-8'))
            data['agents'][0]['skills'].append('multica-retired-skill')
            config.write_text(json.dumps(data), encoding='utf-8')
            (root / 'ROADMAP.md').write_text('outdated roster', encoding='utf-8')
            errors = docs.check_inventory(root)
            self.assertTrue(any('unknown configured skill multica-retired-skill' in e for e in errors))
            self.assertTrue(any('role matrix bindings differ from config: Leader' in e for e in errors))
            self.assertEqual(sum('stale Starter name/count' in e for e in errors), 3)


if __name__ == '__main__':
    unittest.main()
