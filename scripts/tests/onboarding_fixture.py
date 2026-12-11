"""Loopback-only API fixture for native-CLI onboarding acceptance checks."""
import json
import socket
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

PRIVATE, TEAM, OTHER, USER, RUNTIME, RUNTIME2 = [str(uuid.UUID(int=n)) for n in range(101, 107)]
TOKEN = 'OFFLINE_ONBOARDING_AUDIT_TOKEN'
REJECTED_TOKEN = 'OFFLINE_ONBOARDING_REJECTED_TOKEN'
WORKSPACES = [dict(id=PRIVATE, name='Audit private', slug='audit-private'),
              dict(id=TEAM, name='Audit team', slug='audit-team'),
              dict(id=OTHER, name='Audit other', slug='audit-other')]
RUNTIMES = [dict(id=RUNTIME, name='Audit Codex', provider='codex', status='online', workspace_id=PRIVATE,
                 daemon_id=str(uuid.UUID(int=107)), device_info=socket.gethostname() + ' fixture',
                 metadata=dict(launched_by='desktop')),
            dict(id=RUNTIME2, name='Audit second runtime', provider='codex', status='online', workspace_id=PRIVATE)]


class Fixture:
    def __init__(self):
        self.counter = 1000
        self.lock = threading.RLock()
        self.data = {key: {} for key in ('skills', 'agents', 'squads', 'autopilots', 'members', 'bindings', 'projects', 'project_resources')}
        self.requests = []
        self.external_attempts = 0
        self.inventory_requests = 0
        self.inventory_request_id = uuid.UUID(int=500).hex

    def snapshot(self):
        with self.lock:
            return json.dumps(self.data, sort_keys=True)

    def counts(self):
        with self.lock:
            result = {key: len(self.data[key]) for key in ('skills', 'agents', 'squads')}
            result.update({key: sum(len(x) for x in self.data[key].values()) for key in ('members', 'bindings')})
            result['writes'] = sum(x['method'] != 'GET' and '/local-skills' not in x['path'] for x in self.requests)
            result['inventory_requests'] = self.inventory_requests
            result['external_attempts'] = self.external_attempts
            return result

    def route(self, method, path, body, scope):
        pieces = path.strip('/').split('/')
        if method == 'GET' and path == '/api/workspaces':
            return WORKSPACES
        if method == 'GET' and len(pieces) >= 3 and pieces[:2] == ['api', 'workspaces']:
            workspace = next((x for x in WORKSPACES if pieces[2] in (x['id'], x['slug'])), None)
            if workspace is None:
                raise KeyError(path)
            if len(pieces) == 3:
                return workspace
            if pieces[3:] == ['members']:
                return [dict(id=str(uuid.UUID(int=201)), user_id=USER, name='Audit user',
                             workspace_id=workspace['id'], role='admin')]
        if method == 'GET' and path == '/api/me':
            return dict(id=USER, name='Audit user', email='audit@example.invalid')
        if method == 'GET' and path == '/api/runtimes':
            return RUNTIMES
        if scope == PRIVATE and pieces[:2] == ['api', 'autopilots']:
            store = self.data['autopilots']
            if method == 'GET' and len(pieces) == 2:
                return dict(autopilots=list(store.values()), total=len(store))
            record = store[pieces[2]]
            if method == 'GET':
                return dict(autopilot=record, triggers=[], collaborators=[])
            if method == 'DELETE':
                del store[pieces[2]]
                return {}
            raise KeyError(path)
        if (len(pieces) in (4, 5) and pieces[:2] == ['api', 'runtimes']
                and pieces[2] == RUNTIME and pieces[3] == 'local-skills' and scope == PRIVATE):
            if method == 'POST' and len(pieces) == 4:
                self.inventory_requests += 1
            elif method != 'GET' or len(pieces) != 5:
                raise KeyError(path)
            elif pieces[4] != self.inventory_request_id:
                raise KeyError(path)
            if method == 'POST':
                return dict(id=self.inventory_request_id, runtime_id=RUNTIME, status='pending', supported=True)
            return dict(id=self.inventory_request_id, runtime_id=RUNTIME, status='completed', supported=True,
                        skills=[dict(key='fixture-example', name='example-skill', root='provider', provider='codex',
                                     source_path='fixture/skills/example-skill', can_disable=True, file_count=1)])
        if scope == PRIVATE and pieces[:2] == ['api', 'projects'] and len(pieces) == 4 and pieces[3] == 'resources':
            project_id = pieces[2]
            if project_id not in self.data['projects']:
                raise KeyError(path)
            if method == 'GET':
                return dict(resources=self.data['project_resources'].get(project_id, []))
            if method == 'POST':
                self.counter += 1
                value = dict(body, id=str(uuid.UUID(int=self.counter)), project_id=project_id, workspace_id=scope)
                self.data['project_resources'].setdefault(project_id, []).append(value)
                return value
        if len(pieces) < 2 or pieces[1] not in ('skills', 'agents', 'squads', 'projects') or scope != PRIVATE:
            raise KeyError(path)
        kind = pieces[1]
        store = self.data[kind]
        if len(pieces) == 2:
            if method == 'GET':
                values = list(store.values())
                return dict(projects=values) if kind == 'projects' else values
            if method == 'POST':
                self.counter += 1
                entity = dict(body, id=str(uuid.UUID(int=self.counter)), workspace_id=scope)
                if kind == 'agents':
                    entity.setdefault('custom_args', [])
                    entity.setdefault('permission_mode', 'private' if body.get('visibility') == 'private' else 'public_to')
                    self.data['bindings'][entity['id']] = list(body.get('skill_ids', []))
                if kind == 'skills':
                    entity.setdefault('files', [])
                if kind == 'squads':
                    self.data['members'][entity['id']] = []
                store[entity['id']] = entity
                return entity
        entity = store[pieces[2]]
        if kind == 'skills' and pieces[3:] == ['files']:
            if method == 'GET':
                return entity.get('files', [])
            if method in ('POST', 'PUT'):
                files = entity.setdefault('files', [])
                files[:] = [x for x in files if x['path'] != body['path']]
                self.counter += 1
                value = dict(body, id=str(uuid.UUID(int=self.counter)))
                files.append(value)
                return value
        if len(pieces) == 3:
            if method == 'GET':
                return entity
            if method == 'PUT':
                entity.update(body)
                return entity
            if method == 'DELETE':
                if kind == 'skills':
                    del store[entity['id']]
                else:
                    entity['archived_at'] = 'fixture-archived'
                return {}
        if kind == 'agents' and pieces[3:] == ['archive'] and method == 'POST':
            entity['archived_at'] = 'fixture-archived'
            return entity
        if kind == 'agents' and pieces[3] == 'skills':
            bindings = self.data['bindings'][entity['id']]
            if method == 'PUT':
                bindings[:] = body['skill_ids']
            elif method == 'POST' and pieces[4:] == ['add']:
                bindings[:] = list(dict.fromkeys(bindings + body['skill_ids']))
            elif method != 'GET':
                raise KeyError(path)
            return [self.data['skills'][key] for key in bindings]
        if kind == 'squads' and pieces[3:] == ['members']:
            members = self.data['members'][entity['id']]
            if method == 'GET':
                return members
            if method == 'POST':
                self.counter += 1
                value = dict(body, id=str(uuid.UUID(int=self.counter)))
                members.append(value)
                return value
        raise KeyError(path)

    def __enter__(self):
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def reply(self, value, status=200):
                data = json.dumps(value, ensure_ascii=False).encode('utf-8')
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_CONNECT(self):
                fixture.external_attempts += 1
                self.reply({'error': 'External requests blocked by offline audit'}, 403)

            def dispatch(self):
                path = urlsplit(self.path).path
                authorized = self.headers.get('Authorization') == 'Bearer ' + TOKEN
                body = (json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
                        if self.command != 'GET' else None)
                slug = self.headers.get('X-Workspace-Slug')
                scope = (next((x['id'] for x in WORKSPACES if x['slug'] == slug), None)
                         if slug else self.headers.get('X-Workspace-ID'))
                with fixture.lock:
                    request = dict(method=self.command, path=path, authorized=authorized, scope=scope)
                    fixture.requests.append(request)
                    if not authorized:
                        self.reply({'error': 'Fixture token required'}, 401)
                        return
                    if slug and scope is None:
                        self.reply({'error': 'Workspace slug not found'}, 404)
                        return
                    try:
                        value = fixture.route(self.command, path, body, scope)
                    except (KeyError, IndexError, TypeError):
                        request['unsupported'] = True
                        self.reply({'error': 'Unsupported fixture endpoint'}, 404)
                        return
                    self.reply(value)

            do_GET = do_POST = do_PUT = do_DELETE = dispatch

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.url = 'http://127.0.0.1:' + str(self.server.server_port)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
