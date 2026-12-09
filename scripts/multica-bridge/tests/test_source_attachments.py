"""Cross-workspace images must use valid, source-bound signed downloads."""
import base64
import copy
import http.client
import json
import unittest
from unittest.mock import patch
from test_bridge import bridge, TEAM, SOURCE
import source_attachments as attachments


def signed_url(url, expires):
    policy = json.dumps({'Statement': [{'Condition': {'DateLessThan': {'AWS:EpochTime': expires}}}]})
    encoded = base64.b64encode(policy.encode()).decode().translate(str.maketrans('+=/', '-_~'))
    return url + '?Policy=' + encoded + '&Signature=example&Key-Pair-Id=example'


def source_fixture():
    original = 'https://cdn.example.test/workspaces/' + TEAM + '/image.png'
    row = dict(id=SOURCE, workspace_id=TEAM, attachments=[dict(
        id=SOURCE, workspace_id=TEAM, issue_id=SOURCE, url=original,
        markdown_url='https://example.test/api/attachments/' + SOURCE + '/download',
        download_url=signed_url(original, 4102444800))])
    return row, row['attachments'][0]


class SourceAttachmentsTests(unittest.TestCase):
    def test_resolves_exact_source_urls_and_renews_expiring_signatures(self):
        source, asset = source_fixture()
        text = '![screenshot](' + asset['markdown_url'] + ')\n[asset](' + asset['url'] + ')'
        expected = '![screenshot](' + asset['download_url'] + ')\n[asset](' + asset['download_url'] + ')'
        self.assertEqual(attachments.resolve(text, source, now=1000), expected)
        self.assertTrue(attachments.needs_refresh(text, source, now=1000))
        expiring = signed_url(asset['url'], 1200)
        self.assertEqual(attachments.resolve(expiring, source, now=1000), asset['download_url'])
        self.assertTrue(attachments.needs_refresh(expiring, source, now=1000))
        healthy = signed_url(asset['url'], 3000)
        self.assertEqual(attachments.resolve(healthy, source, now=1000), healthy)
        self.assertFalse(attachments.needs_refresh(healthy, source, now=1000))
        self.assertEqual(attachments.resolve(expected, source, now=1000), expected)

    def test_unknown_urls_missing_metadata_and_foreign_attachments_are_preserved(self):
        source, asset = source_fixture()
        text = '![image](' + asset['markdown_url'] + ')'
        for change in ({'workspace_id': SOURCE}, {'issue_id': TEAM}, {'download_url': asset['url']},
                       {'download_url': signed_url('https://other.example.test/image.png', 4102444800)},
                       {'download_url': signed_url(asset['url'], 1100)}, {'download_url': None}):
            with self.subTest(change=change):
                other = copy.deepcopy(source)
                other['attachments'][0].update(change)
                self.assertEqual(attachments.resolve(text, other, now=1000), text)
        for value in (None, {}, []):
            self.assertEqual(attachments.resolve(text, dict(source, attachments=value)), text)
        unknown = text.replace('/download', '/download-other')
        self.assertEqual(attachments.resolve(unknown, source, now=1000), unknown)

    def test_native_cli_attachment_metadata_is_enriched_through_authenticated_rest(self):
        source, asset = source_fixture()
        source.update(title='Source', description='![image](' + asset['markdown_url'] + ')',
                      labels=[], status='in_progress')
        cli = object.__new__(bridge.CLI)
        with patch.object(cli, 'api_client') as factory:
            client = factory.return_value
            client._request.return_value = (source, 200)
            native = copy.deepcopy(source)
            native['attachments'][0]['download_url'] = '/api/attachments/' + SOURCE + '/download'
            enriched = cli.attachment_source(native)
            self.assertEqual(enriched['attachments'][0]['download_url'], asset['download_url'])
            client._request.assert_called_once_with('GET', '/api/issues/' + SOURCE, workspace=TEAM)
            self.assertEqual(native['attachments'][0]['download_url'], '/api/attachments/' + SOURCE + '/download')
            client._request.return_value = (dict(source, description='Concurrent edit'), 200)
            with self.assertRaisesRegex(bridge.BridgeError, 'Source changed'):
                cli.attachment_source(native)
            client._request.side_effect = bridge.MulticaError('secret remote error')
            with self.assertRaisesRegex(bridge.BridgeError, '^Cannot read signed source attachment URLs; writes held.$'):
                cli.attachment_source(native)
            for transient in (
                http.client.RemoteDisconnected('Remote end closed connection'),
                OSError('socket reset'),
                ValueError('bad json'),
                UnicodeDecodeError('utf-8', b'\xff', 0, 1, 'invalid'),
            ):
                with self.subTest(error=type(transient).__name__):
                    client._request.side_effect = transient
                    with self.assertRaisesRegex(bridge.BridgeError, '^Cannot read signed source attachment URLs; writes held.$'):
                        cli.attachment_source(native)

    def test_non_string_attachment_id_is_ignored_without_type_error(self):
        source, asset = source_fixture()
        text = '![image](' + asset['markdown_url'] + ')'
        for bad_id in (None, 123, ''):
            other = copy.deepcopy(source)
            other['attachments'][0]['id'] = bad_id
            self.assertEqual(attachments.resolve(text, other, now=1000), text)


if __name__ == '__main__':
    unittest.main()
