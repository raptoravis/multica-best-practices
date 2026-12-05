"""Verify workspace selectors over HTTP against strict header semantics."""
from pathlib import Path
import sys
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tests'))
from multica_client import MulticaClient, MulticaError
from onboarding_fixture import Fixture, OTHER, PRIVATE, TOKEN, WORKSPACES


class WorkspaceHeaderTests(unittest.TestCase):
    def test_uuid_and_slug_scope_reads_and_writes_to_the_same_workspace(self):
        with Fixture() as fixture:
            client = MulticaClient(fixture.url, token=TOKEN)
            for selector in (PRIVATE, WORKSPACES[0]['slug']):
                with self.subTest(selector=selector):
                    self.assertIsInstance(client.list_skills(selector), list)
                    created, status = client.create_skill(selector, {'name': 'fixture-skill'})
                    self.assertEqual(status, 200)
                    self.assertEqual(created['workspace_id'], PRIVATE)
                    self.assertTrue(all(x['scope'] == PRIVATE for x in fixture.requests))

    def test_uuid_in_slug_header_is_rejected_without_writes(self):
        with Fixture() as fixture:
            request = urllib.request.Request(fixture.url + '/api/skills', headers={
                'Authorization': 'Bearer ' + TOKEN, 'X-Workspace-Slug': PRIVATE})
            with self.assertRaises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(request, timeout=5)
            self.assertEqual(error.exception.code, 404)
            error.exception.close()
            self.assertEqual(fixture.counts()['writes'], 0)

    def test_selectors_do_not_leak_between_requests(self):
        with Fixture() as fixture:
            client = MulticaClient(fixture.url, token=TOKEN)
            client.list_skills(PRIVATE)
            client.list_skills(WORKSPACES[0]['slug'])
            client._request('GET', '/api/workspaces')
            self.assertIsNone(fixture.requests[-1]['scope'])

    def test_hex_slug_is_not_misclassified_as_a_uuid(self):
        for slug in ('deadbeefdeadbeefdeadbeefdeadbeef', 'dead-beef-deadbeef-deadbeef-deadbeef'):
            with self.subTest(slug=slug), patch.dict(WORKSPACES[0], slug=slug), Fixture() as fixture:
                client = MulticaClient(fixture.url, token=TOKEN)
                self.assertEqual(client.list_skills(WORKSPACES[0]['slug']), [])
                self.assertEqual(fixture.requests[-1]['scope'], PRIVATE)

    def test_unavailable_workspace_never_falls_back_to_previous_target(self):
        with Fixture() as fixture:
            client = MulticaClient(fixture.url, token=TOKEN)
            client.create_skill(PRIVATE, {'name': 'fixture-skill'})
            snapshot = fixture.snapshot()
            for selector in (OTHER, WORKSPACES[2]['slug']):
                for action in (lambda: client.list_skills(selector),
                               lambda: client.create_skill(selector, {'name': 'must-not-land'})):
                    with self.assertRaises(MulticaError):
                        action()
                    self.assertEqual(fixture.requests[-1]['scope'], OTHER)
                    self.assertEqual(fixture.snapshot(), snapshot)


if __name__ == '__main__':
    unittest.main()
