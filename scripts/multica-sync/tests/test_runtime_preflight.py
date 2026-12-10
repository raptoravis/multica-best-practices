"""Selected-host observations never mutate daily configuration or task state."""
import copy
import socket
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import runtime_preflight as host
from multica_client import MulticaError

WORKSPACE, RUNTIME, DAEMON, REQUEST, SQUAD, AGENT, OTHER = [str(uuid.UUID(int=n)) for n in range(1, 8)]
BOUNDARY = 'Use only skills whose names start with `multica-` (`multica-*`) for this task.'


class HostFixture:
    def __init__(self):
        self.runtime = dict(id=RUNTIME, workspace_id=WORKSPACE, daemon_id=DAEMON, status='online')
        self.daemon = dict(status='running', daemon_id=DAEMON, server_url='https://api.example.invalid/api',
                           workspaces=[dict(id=WORKSPACE, runtimes=[RUNTIME])])
        self.record = dict(id=REQUEST, runtime_id=RUNTIME, status='completed', supported=True,
                           skills=[dict(name='example-skill', root='provider', source_path='SECRET_PATH'),
                                   dict(name='multica-verification', root='universal')])
        self.squad = dict(id=SQUAD, name='Selected', workspace_id=WORKSPACE, leader_agent_id=AGENT,
                          instructions=BOUNDARY)
        self.agent = dict(id=AGENT, name='Leader', workspace_id=WORKSPACE, runtime_id=RUNTIME,
                          instructions=BOUNDARY, custom_args=['-c', 'custom=SECRET_ARG'])
        self.specs = [dict(name='Leader', stem='leader', skills=['multica-verification'])]
        self.client = Mock()
        self.client.request_runtime_skills.side_effect = lambda *args: copy.deepcopy(self.record)
        self.client.get_runtime_skills_request.side_effect = lambda *args: copy.deepcopy(self.record)
        self.client.list_squads.return_value = [self.squad, dict(id=OTHER, name='Unrelated', workspace_id=OTHER)]
        self.client.get_squad.side_effect = lambda workspace, ident: copy.deepcopy(self.squad)
        self.client.list_squad_members.return_value = [dict(member_type='agent', member_id=AGENT)]
        self.client.get_agent.side_effect = lambda workspace, ident: copy.deepcopy(self.agent)
        self.client.list_agent_skills.return_value = [dict(name='multica-verification', workspace_id=WORKSPACE),
                                                     dict(name='example-skill', workspace_id=WORKSPACE)]

    def native(self, workspace, args):
        if args == ['runtime', 'list']:
            return [copy.deepcopy(self.runtime)]
        if workspace is None and args == ['daemon', 'status']:
            return copy.deepcopy(self.daemon)
        raise AssertionError('Unexpected native mutation')

    def collect(self, **kwargs):
        return host.collect(self.client, self.native, WORKSPACE, RUNTIME, {'Selected': ('leader',)}, self.specs,
                            'https://api.example.invalid', **kwargs)


class InventoryTests(unittest.TestCase):
    def test_compact_and_canonical_request_ids_poll_the_original_identifier(self):
        request_uuid = uuid.UUID('12345678-9abc-4def-8abc-123456789abc')
        for identifier in (str(request_uuid), request_uuid.hex, request_uuid.hex.upper()):
            with self.subTest(identifier=identifier):
                fixture = HostFixture()
                completed = dict(fixture.record, id=identifier)
                fixture.record.update(id=identifier, status='pending')
                fixture.client.get_runtime_skills_request.side_effect = [
                    dict(completed, status='running'), completed]
                result = host.inventory(fixture.client, WORKSPACE, RUNTIME, sleep=lambda _: None)
                self.assertEqual(result['status'], 'COMPLETED')
                self.assertEqual(result['count'], 2)
                self.assertEqual(fixture.client.get_runtime_skills_request.call_count, 2)
                self.assertTrue(all(call.args == (WORKSPACE, RUNTIME, identifier)
                                    for call in fixture.client.get_runtime_skills_request.call_args_list))
        # Request representation support does not relax entity identity checks.
        self.assertFalse(host.identity(uuid.UUID(REQUEST).hex))

    def test_changed_request_or_runtime_identity_is_rejected_during_polling(self):
        identifier = uuid.UUID(REQUEST).hex
        for update in (dict(id=uuid.UUID(OTHER).hex), dict(id=REQUEST), dict(runtime_id=OTHER)):
            fixture = HostFixture()
            fixture.record.update(id=identifier, status='pending')
            fixture.client.get_runtime_skills_request.side_effect = [dict(fixture.record, **update)]
            result = host.inventory(fixture.client, WORKSPACE, RUNTIME, sleep=lambda _: None)
            self.assertEqual(result['status'], 'IDENTITY_MISMATCH')
            self.assertNotIn('count', result)

    def test_malformed_request_ids_stop_before_polling_without_exposing_input(self):
        for identifier in (None, '', '0' * 32, str(uuid.UUID(int=0)), '../../SECRET',
                           '{' + REQUEST + '}', 'urn:uuid:' + REQUEST, ' ' + REQUEST,
                           REQUEST + '?SECRET', REQUEST + '%2fSECRET', 123):
            fixture = HostFixture()
            fixture.record['id'] = identifier
            result = host.inventory(fixture.client, WORKSPACE, RUNTIME)
            self.assertEqual(result['status'], 'INVALID_DATA')
            fixture.client.get_runtime_skills_request.assert_not_called()
            self.assertNotIn('SECRET', json.dumps(result))

    def test_completed_inventory_including_empty_is_distinct_from_unknown(self):
        fixture = HostFixture()
        for skills in (fixture.record['skills'], [], None):
            with self.subTest(skills=skills):
                fixture.record.pop('skills', None)
                if skills is not None:
                    fixture.record['skills'] = skills
                result = host.inventory(fixture.client, WORKSPACE, RUNTIME)
                self.assertEqual(result['status'], 'COMPLETED')
                self.assertEqual(result['count'], len(skills or []))
                self.assertEqual(result['actual_task'], 'UNOBSERVED')
                self.assertNotIn('SECRET', json.dumps(result))

    def test_pending_running_unsupported_failed_timeout_and_invalid_states(self):
        for state, supported, expected in [('pending', True, 'TIMED_OUT'), ('running', True, 'TIMED_OUT'),
                                          ('completed', False, 'UNSUPPORTED'), ('failed', True, 'FAILED'),
                                          ('timeout', True, 'TIMED_OUT'), ('unexpected', True, 'INVALID_DATA')]:
            with self.subTest(state=state):
                fixture = HostFixture()
                fixture.record.update(status=state, supported=supported, error='SECRET_SERVER_ERROR')
                result = host.inventory(fixture.client, WORKSPACE, RUNTIME, attempts=2, sleep=lambda _: None)
                self.assertEqual(result['status'], expected)
                self.assertNotIn('count', result)
                self.assertLessEqual(fixture.client.get_runtime_skills_request.call_count, 2)
                self.assertNotIn('SECRET', json.dumps(result))

    def test_mismatch_malformed_and_transport_errors_never_become_empty_success(self):
        for record, expected in [(dict(id=REQUEST, runtime_id=OTHER, status='completed', supported=True), 'IDENTITY_MISMATCH'),
                                 (dict(id='../../SECRET'), 'INVALID_DATA'),
                                 (dict(id=REQUEST, runtime_id=RUNTIME, status='completed', supported=True, skills=None), 'INVALID_DATA')]:
            fixture = HostFixture(); fixture.record = record
            self.assertEqual(host.inventory(fixture.client, WORKSPACE, RUNTIME)['status'], expected)
        for error, expected in [(TimeoutError('SECRET'), 'TIMED_OUT'),
                                (MulticaError('SECRET', category='timeout'), 'TIMED_OUT'),
                                (MulticaError('SECRET', status=404), 'UNSUPPORTED_ENDPOINT'),
                                (MulticaError('SECRET', status=401), 'AUTHENTICATION_REJECTED'),
                                (MulticaError('SECRET'), 'UNAVAILABLE')]:
            fixture = HostFixture(); fixture.client.request_runtime_skills.side_effect = error
            result = host.inventory(fixture.client, WORKSPACE, RUNTIME)
            self.assertEqual(result['status'], expected)
            self.assertNotIn('SECRET', json.dumps(result))

    def test_preview_never_requests_inventory(self):
        fixture = HostFixture()
        result = fixture.collect(preview=True)
        self.assertEqual(result['inventory']['status'], 'NOT_REQUESTED_PREVIEW')
        fixture.client.request_runtime_skills.assert_not_called()
        fixture.client.get_runtime_skills_request.assert_not_called()


class SelectedHostTests(unittest.TestCase):
    def test_desktop_same_device_is_recognized_without_native_daemon(self):
        for state in ('stopped', 'unavailable', 'other-native-daemon'):
            with self.subTest(state=state):
                fixture = HostFixture()
                fixture.runtime.update(metadata=dict(launched_by='desktop'),
                                       device_info=socket.gethostname().upper() + ' · desktop-version')
                if state == 'stopped':
                    fixture.daemon.update(status='stopped')
                elif state == 'other-native-daemon':
                    fixture.daemon.update(daemon_id=OTHER)
                else:
                    original = fixture.native
                    def native(workspace, args):
                        if args == ['daemon', 'status']:
                            raise RuntimeError('SECRET')
                        return original(workspace, args)
                    fixture.native = native
                result = fixture.collect()
                self.assertEqual(result['local_ownership'], 'DESKTOP_SAME_DEVICE')
                self.assertTrue(result['local_evidence']['desktop_device_match'])
                self.assertEqual(result['actual_task'], 'UNOBSERVED')
                self.assertFalse(result['execution_ready'])
                self.assertEqual(result['roles']['status'], 'DECLARED')
                self.assertNotIn('SECRET', json.dumps(result))

    def test_desktop_metadata_cannot_bypass_workspace_or_device_identity(self):
        changes = [dict(device_info='different-host runtime'), dict(device_info=None),
                   dict(metadata=dict(launched_by='cli')), dict(metadata=[]),
                   dict(daemon_id='invalid'), dict(archived_at='date'), dict(workspace_id=OTHER)]
        for change in changes:
            fixture = HostFixture()
            fixture.daemon.update(status='stopped')
            fixture.runtime.update(metadata=dict(launched_by='desktop'),
                                   device_info=socket.gethostname() + ' · desktop-version')
            fixture.runtime.update(change)
            result = fixture.collect()
            self.assertEqual(result['local_ownership'], 'UNOBSERVED')
            self.assertFalse(result['local_evidence']['desktop_device_match'])

    def test_exact_native_daemon_evidence_keeps_its_stronger_identity_status(self):
        fixture = HostFixture()
        fixture.runtime.update(metadata=dict(launched_by='desktop'), device_info=socket.gethostname() + ' runtime')
        result = fixture.collect()
        self.assertEqual(result['local_ownership'], 'EXACT_LOCAL')
        self.assertTrue(result['local_evidence']['desktop_device_match'])

    def test_prefixed_squad_and_agent_names_validate_required_skills(self):
        fixture = HostFixture()
        fixture.squad['name'] = 'alice[pc-work]-DevSquad'
        fixture.agent['name'] = 'alice[pc-work]-Leader'
        specs = [dict(name='alice[pc-work]-Leader', stem='leader', skills=['multica-verification'])]
        result = host.collect(fixture.client, fixture.native, WORKSPACE, RUNTIME,
                              {'alice[pc-work]-DevSquad': ('leader',)}, specs, 'https://api.example.invalid')
        self.assertEqual(result['roles']['status'], 'DECLARED')
        self.assertEqual(result['roles']['missing_skills'], 0)

    def test_exact_identity_and_enabled_external_skills_preserve_args_and_never_prove_execution_ready(self):
        fixture = HostFixture()
        original = copy.deepcopy((fixture.agent, fixture.runtime, fixture.daemon, fixture.record))
        for _ in range(2):
            result = fixture.collect()
            self.assertEqual(result['local_ownership'], 'EXACT_LOCAL')
            self.assertEqual(result['roles']['status'], 'DECLARED')
            self.assertEqual(result['inventory']['count'], 2)
            self.assertNotIn('non_multica_count', result['inventory'])
            self.assertNotIn('isolation', result)
            self.assertFalse(result['execution_ready'])
            self.assertEqual(result['human_gates']['G0'], 'DEFAULT_APPROVED_UNLESS_HIGH_RISK')
            self.assertNotIn('SECRET', json.dumps(result))
        self.assertEqual((fixture.agent, fixture.runtime, fixture.daemon, fixture.record), original)
        permitted = {'list_squads', 'get_squad', 'list_squad_members', 'get_agent', 'list_agent_skills',
                     'request_runtime_skills', 'get_runtime_skills_request'}
        self.assertTrue(all(call[0] in permitted for call in fixture.client.mock_calls))
        self.assertTrue(all(call.args[1] == AGENT for call in fixture.client.get_agent.call_args_list))

    def test_remote_stopped_mismatched_daemon_workspace_runtime_and_origin(self):
        changes = [lambda f: f.daemon.update(status='stopped'),
                   lambda f: f.daemon.update(daemon_id=OTHER),
                   lambda f: f.daemon.update(workspaces=[dict(id=OTHER, runtimes=[RUNTIME])]),
                   lambda f: f.daemon.update(workspaces=[dict(id=WORKSPACE, runtimes=[OTHER])]),
                   lambda f: f.daemon.update(server_url='https://other.example.invalid'),
                   lambda f: f.daemon.update(server_url='https://SECRET@api.example.invalid')]
        for change in changes:
            fixture = HostFixture(); change(fixture)
            result = fixture.collect()
            self.assertNotEqual(result['local_ownership'], 'EXACT_LOCAL')
            self.assertEqual(result['inventory']['status'], 'COMPLETED')
            self.assertFalse(result['execution_ready'])

    def test_runtime_identity_and_offline_do_not_create_inventory_requests(self):
        for change in (lambda f: f.runtime.update(workspace_id=OTHER), lambda f: f.runtime.update(status='offline')):
            fixture = HostFixture(); change(fixture)
            result = fixture.collect()
            fixture.client.request_runtime_skills.assert_not_called()
            self.assertIn(result['runtime_status'], ('OFFLINE', 'IDENTITY_MISMATCH'))

    def test_foreign_or_malformed_squad_identity_stops_before_detail_or_agent_reads(self):
        for update in (dict(workspace_id=OTHER), dict(id='../../unrelated'), dict(id=str(uuid.UUID(int=0)))):
            fixture = HostFixture(); fixture.squad.update(update)
            result = fixture.collect()['roles']
            self.assertEqual(result['status'], 'BLOCKED')
            self.assertGreater(result['identity_mismatches'], 0)
            fixture.client.get_squad.assert_not_called()
            fixture.client.get_agent.assert_not_called()

    def test_selected_roles_missing_bindings_and_identities(self):
        for change, field in [(lambda f: f.client.list_agent_skills.__setattr__('return_value', []), 'missing_skills'),
                              (lambda f: f.client.list_agent_skills.__setattr__('return_value', [dict(name='multica-verification', enabled=False)]), 'missing_skills'),
                              (lambda f: f.agent.update(workspace_id=OTHER), 'identity_mismatches'),
                              (lambda f: f.agent.update(runtime_id=OTHER), 'identity_mismatches'),
                              (lambda f: f.specs.append(dict(name='Backend', stem='backend', skills=[])), 'missing_roles')]:
            with self.subTest(field=field):
                fixture = HostFixture(); change(fixture)
                result = fixture.collect()['roles']
                self.assertEqual(result['status'], 'BLOCKED')
                self.assertGreater(result[field], 0)
                if field == 'missing_skills':
                    self.assertEqual(result['details'][0], dict(role='leader', missing_skills=['multica-verification']))

    def test_non_multica_skills_in_instructions_do_not_block(self):
        fixture = HostFixture()
        fixture.agent.update(instructions='Must use doki-feature-workflow')
        result = fixture.collect()['roles']
        self.assertEqual(result['status'], 'DECLARED')

    def test_each_squad_requires_its_own_members_and_actual_leader(self):
        from starter_names import STARTER_STEMS
        for failure in (None, 'missing_fix_member', 'wrong_fix_leader'):
            with self.subTest(failure=failure):
                fixture = HostFixture()
                stems = STARTER_STEMS['software-development']
                agents = {stem: dict(fixture.agent, id=str(uuid.UUID(int=100 + index)), name=stem)
                          for index, stem in enumerate(stems)}
                specs = [dict(stem=stem, name=stem, skills=[]) for stem in stems]
                squads = {SQUAD: dict(fixture.squad, name='Development', leader_agent_id=agents['leader']['id']),
                          OTHER: dict(fixture.squad, id=OTHER, name='Fix', leader_agent_id=agents['leader']['id'])}
                rosters = {'Development': stems, 'Fix': STARTER_STEMS['bug-fix']}
                members = {squad['id']: [dict(member_type='agent', member_id=agents[stem]['id'])
                                         for stem in rosters[squad['name']]] for squad in squads.values()}
                if failure == 'missing_fix_member':
                    members[OTHER] = [member for member in members[OTHER] if member['member_id'] != agents['tester']['id']]
                if failure == 'wrong_fix_leader':
                    squads[OTHER]['leader_agent_id'] = agents['reviewer']['id']
                fixture.client.list_squads.return_value = list(squads.values())
                fixture.client.get_squad.side_effect = lambda workspace, ident: copy.deepcopy(squads[ident])
                fixture.client.list_squad_members.side_effect = lambda workspace, ident: copy.deepcopy(members[ident])
                by_id = {agent['id']: agent for agent in agents.values()}
                fixture.client.get_agent.side_effect = lambda workspace, ident: copy.deepcopy(by_id[ident])
                result = host.roles(fixture.client, WORKSPACE, RUNTIME, rosters, specs)
                self.assertEqual(result['status'], 'DECLARED' if failure is None else 'BLOCKED')
                self.assertEqual(result['missing_roles'], 1 if failure == 'missing_fix_member' else 0)
                self.assertEqual(result['wrong_leaders'], 1 if failure == 'wrong_fix_leader' else 0)
                self.assertEqual(fixture.client.get_agent.call_count, len(agents))

    def test_runtime_and_daemon_failures_are_independent_and_correctly_attributed(self):
        scenarios = [(None, None), (TimeoutError('SECRET'), None), (RuntimeError('SECRET'), None),
                     (None, TimeoutError('SECRET')), (None, RuntimeError('SECRET')),
                     (MulticaError('SECRET', category='timeout'), RuntimeError('SECRET')),
                     (RuntimeError('SECRET'), MulticaError('SECRET', category='timeout'))]
        for runtime_error, daemon_error in scenarios:
            with self.subTest(runtime_error=type(runtime_error), daemon_error=type(daemon_error)):
                fixture = HostFixture()
                def native(workspace, args):
                    error = runtime_error if args == ['runtime', 'list'] else daemon_error
                    if error:
                        raise error
                    return fixture.native(workspace, args)
                callback = Mock(side_effect=native)
                result = host.collect(fixture.client, callback, WORKSPACE, RUNTIME,
                                      {'Selected': ('leader',)}, fixture.specs, 'https://api.example.invalid')
                def status(error, success):
                    return ('TIMED_OUT' if isinstance(error, TimeoutError) or getattr(error, 'category', None) == 'timeout'
                            else 'UNAVAILABLE') if error else success
                self.assertEqual(result['runtime_status'], status(runtime_error, 'ONLINE'))
                self.assertEqual(result['daemon_status'], status(daemon_error, 'RUNNING'))
                self.assertEqual(callback.call_args_list[0].args, (WORKSPACE, ['runtime', 'list']))
                self.assertEqual(callback.call_args_list[1].args, (None, ['daemon', 'status']))
                self.assertEqual(fixture.client.request_runtime_skills.call_count, 0 if runtime_error else 1)
                self.assertNotIn('SECRET', json.dumps(result))


if __name__ == '__main__':
    unittest.main()
