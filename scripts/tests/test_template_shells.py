"""Exercise template shell pipelines without contacting external services."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / 'templates/zh_CN/skills'
GIT_BASH = Path('C:/Program Files/Git/bin/bash.exe')
BASH = str(GIT_BASH) if GIT_BASH.is_file() else shutil.which('bash')


@unittest.skipUnless(BASH and importlib.util.find_spec('yaml'), 'Bash and PyYAML required')
class TemplateShellTests(unittest.TestCase):
    skills = SKILLS
    def run_shell(self, script, args, env, prelude=''):
        result = subprocess.run(
            [BASH, '-c', prelude + '\nbash "$@"', 'template-test', str(script), *args],
            env={**os.environ, **env}, capture_output=True, text=True,
            encoding='utf-8', timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def test_jira_transition_consumes_the_returned_transition_list(self):
        script = self.skills / 'platform/multica-platform-jira/scripts/jira.sh'
        with tempfile.TemporaryDirectory(prefix='jira transition ') as folder:
            capture = Path(folder) / 'transition.json'
            output = self.run_shell(script, ['transition', 'PROJ-1', 'Done'],
                dict(JIRA_URL='https://issues.example.com', JIRA_USERNAME='fixture-user',
                     JIRA_PASSWORD='fixture-password', CAPTURE=str(capture)),
                '''curl() {
  case " $* " in
    *" -X POST "*)
      while [ "$#" -gt 0 ]; do
        if [ "$1" = -d ]; then printf '%s' "$2" > "$CAPTURE"; break; fi
        shift
      done ;;
    *) printf '%s' '{"transitions":[{"id":"7","name":"Finish","to":{"name":"Done"}}]}' ;;
  esac
}; export -f curl''')
            self.assertIn('Done', output)
            self.assertEqual(json.loads(capture.read_text(encoding='utf-8')), {'transition': {'id': '7'}})

    def test_confluence_inline_and_file_content_and_json_response(self):
        script = self.skills / 'platform/multica-platform-confluence/scripts/confluence.sh'
        with tempfile.TemporaryDirectory(prefix="template ' paths ") as folder:
            root = Path(folder)
            capture = root / 'payload.json'
            mock = root / 'mock_http.py'
            mock.write_text(
                'import json, os, sys\n'
                'from pathlib import Path\n'
                'payload = json.load(sys.stdin)\n'
                'Path(os.environ["CAPTURE"]).write_text(json.dumps(payload), encoding="utf-8")\n'
                'print(json.dumps({"id":"42", "title":payload["title"], '
                '"_links":{"base":"https://docs.example.com/wiki", "webui":"/spaces/PROJ/pages/42"}}))\n'
                'print("201")\n', encoding='utf-8',
            )
            html = '<p>Quoted \' content $(echo unsafe) & 中文</p>'
            content = root / 'page.html'
            content.write_text(html, encoding='utf-8')
            env = dict(CONFLUENCE_URL='https://docs.example.com/wiki',
                       CONFLUENCE_AUTH_MODE='token', CONFLUENCE_TOKEN='fixture-token',
                       DEFAULT_SPACE='PROJ', DEFAULT_PARENT='1',
                       MOCK_HTTP=str(mock), CAPTURE=str(capture))
            for args in (['create-page', '--json', 'A "title"', '1', html, 'PROJ'],
                         ['create-page', '--json', '--content-file', str(content), 'A "title"', '1', '', 'PROJ']):
                with self.subTest(args=args):
                    output = self.run_shell(script, args, env,
                        'curl() { python3 "$MOCK_HTTP"; }; export -f curl')
                    self.assertEqual(json.loads(output)['url'], 'https://docs.example.com/wiki/spaces/PROJ/pages/42')
                    payload = json.loads(capture.read_text(encoding='utf-8'))
                    self.assertEqual(payload['body']['storage']['value'], html)
                    self.assertEqual(payload['title'], 'A "title"')

    def test_prd_propagates_page_url_and_real_newlines_to_jira(self):
        script = self.skills / 'product-manager/multica-pm-artifact-publish/scripts/publish-prd.sh'
        with tempfile.TemporaryDirectory(prefix="prd ' paths ") as folder:
            root = Path(folder)
            confluence = root / 'multica-platform-confluence'
            jira = root / 'multica-platform-jira'
            for skill in (confluence, jira):
                (skill / 'scripts').mkdir(parents=True)
                (skill / 'SKILL.md').write_text('fixture', encoding='utf-8')
            (confluence / 'config.yaml').write_text(
                'confluence:\n  default_parent_page_id: "1"\n  default_space: PROJ\n', encoding='utf-8')
            (confluence / 'scripts/confluence.sh').write_text(
                '#!/bin/bash\nprintf \'%s\\n\' \'{"id":"42","url":"https://docs.example.com/pages/42"}\'\n',
                encoding='utf-8')
            (jira / 'scripts/jira.sh').write_text(
                '#!/bin/bash\nwhile [ "$#" -gt 0 ]; do\n'
                '  if [ "$1" = --description ]; then printf "%s" "$2" > "$CAPTURE"; break; fi\n'
                '  shift\ndone\nprintf "PROJ-1\\n"\n', encoding='utf-8')
            html = root / 'page.html'
            html.write_text('<p>PRD</p>', encoding='utf-8')
            capture = root / 'description.txt'
            output = self.run_shell(script,
                ['--project', 'PROJ', '--summary', 'Requirement', '--html-file', str(html)],
                dict(MULTICA_SKILLS_ROOT=str(root), CAPTURE=str(capture)))
            self.assertIn('PageId: 42', output)
            self.assertEqual(capture.read_text(encoding='utf-8'),
                             'h1. Requirement Document\n\nConfluence: https://docs.example.com/pages/42\n')


class EnglishTemplateShellTests(TemplateShellTests):
    skills = ROOT / 'templates/en_US/skills'


if __name__ == '__main__':
    unittest.main()
