"""Regression coverage for credential boundaries and Jira Cloud descriptions."""
import importlib.util
import io
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[2] / 'templates/zh_CN/skills/platform'


def load_script(path, requests):
    spec = importlib.util.spec_from_file_location('template_reader_fixture', ROOT / path)
    module = importlib.util.module_from_spec(spec)
    # These command-line readers configure terminal streams at import time.
    with patch.object(sys, 'stdout', io.StringIO()), patch.object(sys, 'stderr', io.StringIO()), \
            patch.dict(sys.modules, {'requests': requests, 'local_env': SimpleNamespace()}):
        spec.loader.exec_module(module)
    return module


class TemplateReaderTests(unittest.TestCase):
    def test_image_credentials_follow_origin_on_every_redirect(self):
        requests = SimpleNamespace(get=Mock(), TooManyRedirects=RuntimeError)
        reader = load_script('multica-platform-confluence/scripts/fetch_page_by_url.py', requests)
        origin = reader._origin('https://docs.example.com/wiki')
        credentials = {'Authorization': 'fixture-auth', 'Cookie': 'fixture-cookie'}
        requests.get.side_effect = [
            SimpleNamespace(status_code=302, headers={'Location': 'https://images.example.com/a.png'}),
            SimpleNamespace(status_code=302, headers={'Location': 'https://docs.example.com/b.png'}),
            SimpleNamespace(status_code=200, headers={}),
        ]
        reader._get_with_same_origin_auth('https://docs.example.com/a.png', origin, credentials)
        self.assertEqual([c.kwargs['headers'] for c in requests.get.call_args_list],
                         [credentials, {}, credentials])
        self.assertTrue(all(c.kwargs['allow_redirects'] is False for c in requests.get.call_args_list))

    def test_image_credentials_exclude_other_ports_and_protocols(self):
        requests = SimpleNamespace(get=Mock(return_value=SimpleNamespace(status_code=200, headers={})),
                                   TooManyRedirects=RuntimeError)
        reader = load_script('multica-platform-confluence/scripts/fetch_page_by_url.py', requests)
        origin = reader._origin('https://docs.example.com/wiki')
        for url in ('http://docs.example.com/image', 'https://docs.example.com:8443/image',
                    'https://other.example.com/image'):
            with self.subTest(url=url):
                reader._get_with_same_origin_auth(url, origin, {'Authorization': 'fixture-auth'})
                self.assertEqual(requests.get.call_args.kwargs['headers'], {})
        requests.get.reset_mock()
        with self.assertRaises(ValueError):
            reader._get_with_same_origin_auth('file:///private/image', origin, {})
        requests.get.assert_not_called()

    def test_jira_cloud_adf_description_preserves_nested_text(self):
        reader = load_script('multica-platform-jira/scripts/get_issue.py', SimpleNamespace())
        adf = {'type': 'doc', 'content': [
            {'type': 'heading', 'attrs': {'level': 2}, 'content': [{'type': 'text', 'text': 'Acceptance'}]},
            {'type': 'bulletList', 'content': [{'type': 'listItem', 'content': [
                {'type': 'paragraph', 'content': [{'type': 'text', 'text': 'Keep nested content'}]},
            ]}]},
        ]}
        text = reader.extract_text_with_structure(adf)
        self.assertIn('Acceptance', text)
        self.assertIn('Keep nested content', text)


if __name__ == '__main__':
    unittest.main()
