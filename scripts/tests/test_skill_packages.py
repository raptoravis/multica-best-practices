"""Portable packages must resolve dependencies without the retired shared _lib."""
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
PYTHON_RESOLVERS = [
    ROOT / f'templates/{lang}/skills/tester/{skill}/scripts/resolve_skills.py'
    for lang in ('zh_CN', 'en_US')
    for skill in ('multica-test-t1-design', 'multica-test-t3-api-automation')
] + [ROOT / f'templates/{lang}/skills/devops/multica-artifact-cicd-sync/scripts/resolve_skills.py'
     for lang in ('zh_CN', 'en_US')]
SHELL_RESOLVERS = [ROOT / f'templates/{lang}/skills/{rel}/resolve_skills.sh'
                   for lang in ('zh_CN', 'en_US') for rel in (
    'architect/multica-artifact-architect/scripts',
    'product-manager/multica-pm-artifact-publish/scripts',
    'platform/multica-platform-confluence/scripts/lib',
)]
SKILL = 'multica-platform-jira'


def package(path):
    path.mkdir(parents=True)
    (path / 'SKILL.md').write_text('---\nname: ' + SKILL + '\n---\n', encoding='utf-8')
    return path.resolve()


class SkillPackageTests(unittest.TestCase):
    def test_all_bilingual_import_payloads_have_complete_matching_assets(self):
        sys.path.insert(0, str(ROOT / 'scripts/multica-sync'))
        import sync_skills
        chinese = ROOT / 'templates/zh_CN/skills'
        english = ROOT / 'templates/en_US/skills'
        sources = sorted(chinese.rglob('SKILL.md'))
        self.assertEqual(len(sources), 29)
        for source in sources:
            relative = source.parent.relative_to(chinese)
            with self.subTest(skill=relative.as_posix()):
                left = sync_skills.build_payload(source.parent)
                right = sync_skills.build_payload(english / relative)
                self.assertEqual(left['name'], right['name'])
                left_files = {entry['path']: entry['content'] for entry in left['files']}
                right_files = {entry['path']: entry['content'] for entry in right['files']}
                self.assertEqual(set(left_files), set(right_files))
                for name in left_files:
                    if not name.endswith('.md'):
                        self.assertEqual(left_files[name], right_files[name], name)
                self.assertFalse(any(name == '.env' or '__pycache__' in name
                                     or ('.local.' in name and not name.endswith('.example'))
                                     for name in right_files))

    @unittest.skipUnless(importlib.util.find_spec('yaml'), 'PyYAML required for skill frontmatter validation')
    def test_bilingual_frontmatter_preserves_execution_metadata(self):
        import yaml
        chinese = ROOT / 'templates/zh_CN/skills'
        english = ROOT / 'templates/en_US/skills'
        for source in chinese.rglob('SKILL.md'):
            with self.subTest(skill=source.parent.name):
                left = yaml.safe_load(source.read_text(encoding='utf-8-sig').split('---', 2)[1])
                right = yaml.safe_load((english / source.relative_to(chinese)).read_text(encoding='utf-8-sig').split('---', 2)[1])
                self.assertEqual(left['name'], right['name'])
                for key in ('orchestrates', 'runtime', 'credentials', 'local_draft', 'origin'):
                    self.assertEqual((left.get('metadata') or {}).get(key),
                                     (right.get('metadata') or {}).get(key), key)

    def test_bilingual_t1_json_example_obeys_shared_script_contract(self):
        import re
        for language in ('zh_CN', 'en_US'):
            base = ROOT / f'templates/{language}/skills/tester/multica-test-t1-design'
            text = (base / 'references/output-format.md').read_text(encoding='utf-8')
            data = json.loads(re.search(r'```json\n(.*?)\n```', text, re.S)[1])
            spec = importlib.util.spec_from_file_location('t1_example_contract', base / 'scripts/generate_test_cases.py')
            module = importlib.util.module_from_spec(spec)
            with patch.dict(sys.modules, {spec.name: module}), \
                    patch.object(sys, 'stdout', io.StringIO()), patch.object(sys, 'stderr', io.StringIO()):
                spec.loader.exec_module(module)
                for case in data['functional']:
                    with self.subTest(language=language, case=case['case_id']):
                        module.FunctionalTestCase(**case)
                        self.assertTrue(case['steps'])
                        self.assertEqual(len(case['steps']), len(case['expected_results']))
                        self.assertIn(case['priority'], ('P1', 'P2', 'P3'))
            expected = {'functional': len(data['functional']), 'api': len(data['api'])}
            expected['total'] = sum(expected.values())
            self.assertEqual(data['generated_summary'], expected)

    def test_control_plane_scope_keeps_complete_local_delivery_and_independent_gates(self):
        for language in ('zh_CN', 'en_US'):
            for role, name in (('tester', 'multica-test-t1-design'), ('tester', 'multica-test-orchestration'),
                               ('reviewer', 'multica-review-test')):
                text = (ROOT/'templates'/language/'skills'/role/name/'SKILL.md').read_text(encoding='utf-8')
                self.assertIn('CONTROL_PLANE_READONLY', text)
                self.assertIn('G0/G4', text)
                self.assertIn('UNOBSERVED', text)
                self.assertIn('BLOCKED', text)
                if language == 'zh_CN':
                    self.assertIn('完整用例 Markdown / JSON', text)
                    self.assertIn('非产出者仍须独立评审', text)
                    self.assertIn('其他业务任务继续遵循', text)
                else:
                    self.assertIn('complete case Markdown/JSON', text)
                    self.assertIn('non-producer still independently reviews', text)
                    self.assertIn('Other business tasks retain', text)
    def test_python_resolves_flat_grouped_and_explicit_roots_and_rejects_ambiguity(self):
        for resolver in PYTHON_RESOLVERS:
            with self.subTest(resolver=str(resolver)), tempfile.TemporaryDirectory() as directory:
                spec = importlib.util.spec_from_file_location('package_resolver', resolver)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                root = Path(directory)
                flat = package(root / 'flat' / SKILL)
                grouped = package(root / 'grouped/platform' / SKILL)
                with patch.dict(os.environ):
                    os.environ.pop('MULTICA_SKILLS_ROOT', None)
                    self.assertEqual(module.resolve_skill_dir(SKILL, root / 'flat/multica-caller'), flat)
                    self.assertEqual(module.resolve_skill_dir(SKILL, root / 'grouped/tester/multica-caller'), grouped)
                    os.environ['MULTICA_SKILLS_ROOT'] = str(root / 'grouped')
                    self.assertEqual(module.resolve_skill_dir(SKILL, root / 'flat/multica-caller'), grouped)
                    package(root / 'grouped/duplicate' / SKILL)
                    with self.assertRaisesRegex(ValueError, 'Ambiguous'):
                        module.resolve_skill_dir(SKILL, root / 'flat/multica-caller')
                    os.environ['MULTICA_SKILLS_ROOT'] = str(root / 'missing')
                    with self.assertRaises(FileNotFoundError):
                        module.resolve_skill_dir(SKILL, root / 'flat/multica-caller')
                    with self.assertRaises(ValueError):
                        module.resolve_skill_dir('../multica-platform-jira', root)

    def test_resolvers_are_shipped_in_import_payloads(self):
        import sys
        sys.path.insert(0, str(ROOT / 'scripts/multica-sync'))
        import sync_skills
        for resolver in PYTHON_RESOLVERS + SHELL_RESOLVERS:
            skill = next(parent for parent in resolver.parents if (parent / 'SKILL.md').is_file())
            files = sync_skills.collect_files(skill)
            self.assertIn(resolver.relative_to(skill).as_posix(), {f['path'] for f in files})

    def test_shell_resolvers_match_python_layout_and_failure_behavior(self):
        git_bash = Path('C:/Program Files/Git/bin/bash.exe')
        bash = str(git_bash) if git_bash.is_file() else shutil.which('bash')
        if not bash:
            self.skipTest('Bash unavailable; Python resolver and package checks still run')
        for resolver in SHELL_RESOLVERS:
            with self.subTest(resolver=str(resolver)), tempfile.TemporaryDirectory(prefix='skill paths ') as directory:
                root = Path(directory)
                flat = package(root / 'flat' / SKILL)
                grouped = package(root / 'grouped/platform' / SKILL)
                caller = root / 'grouped/tester/multica-caller'
                caller.mkdir(parents=True)
                env = dict(os.environ)
                env.pop('MULTICA_SKILLS_ROOT', None)

                def run(calling):
                    return subprocess.run([bash, '-c', 'source "$1"; resolve_skill_dir "$2" "$3"',
                                           'resolver-test', resolver.as_posix(), SKILL, calling.as_posix()],
                                          env=env, capture_output=True, text=True, timeout=20)

                for calling, expected in ((root / 'flat/multica-caller', flat), (caller, grouped)):
                    result = run(calling)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    suffix = '/' + expected.relative_to(root).as_posix()
                    self.assertTrue(result.stdout.strip().replace('\\', '/').endswith(suffix))
                env['MULTICA_SKILLS_ROOT'] = (root / 'grouped').as_posix()
                selected = run(root / 'flat/multica-caller')
                self.assertEqual(selected.returncode, 0)
                self.assertTrue(selected.stdout.strip().endswith('/grouped/platform/' + SKILL))
                package(root / 'grouped/duplicate' / SKILL)
                self.assertNotEqual(run(caller).returncode, 0)
                env['MULTICA_SKILLS_ROOT'] = (root / 'missing').as_posix()
                self.assertNotEqual(run(caller).returncode, 0)


if __name__ == '__main__':
    unittest.main()
