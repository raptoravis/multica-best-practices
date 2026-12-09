const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {
  apifoxJson,
  buildUpdatePayload,
  assertPathOk,
  extractFirstJson,
} = require('../scripts/lib/apifox');

const fullCase = {
  name: 'case',
  categoryId: 211,
  apiDetailId: 3506053,
  method: 'POST',
  path: '/api/subject/file/replace',
  responseId: 3493513,
  parameters: { path: [], query: [], header: [], cookie: [] },
  commonParameters: {},
  requestBody: { type: 'application/json', data: '{}' },
  preProcessors: [{ type: 'placeholder' }, { type: 'commonScript', data: [1] }],
  postProcessors: [],
  options: { responseValidate: true, keep: true },
  advancedSettings: { disabledSystemHeaders: {}, keep: true },
};

test('update payload preserves identity and deeply merges protected options', () => {
  const payload = buildUpdatePayload(fullCase, {
    responseId: 0,
    options: { responseValidate: false },
    advancedSettings: { followRedirect: false },
  });
  assert.equal(payload.path, fullCase.path);
  assert.equal(payload.method, fullCase.method);
  assert.equal(payload.apiDetailId, fullCase.apiDetailId);
  assert.deepEqual(payload.options, { responseValidate: false, keep: true });
  assert.deepEqual(payload.advancedSettings, {
    disabledSystemHeaders: {},
    keep: true,
    followRedirect: false,
  });
  assert.equal(payload.preProcessors.length, 1);
});

test('empty method and path are rejected instead of silently defaulting', () => {
  assert.throws(() => buildUpdatePayload({ ...fullCase, method: '' }, {}), /method 为空/);
  assert.throws(() => assertPathOk({ ...fullCase, path: '' }), /path 为空/);
});

test('CLI JSON extraction ignores warnings before and after object', () => {
  const parsed = JSON.parse(
    extractFirstJson('warning before\n{"success":true,"data":{"text":"} inside"}}\nwarning after')
  );
  assert.equal(parsed.success, true);
  assert.equal(parsed.data.text, '} inside');
});

test('batch shims use Node and preserve shell metacharacters as literal arguments', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'apifox cli '));
  const previous = process.env.APIFOX_CLI;
  try {
    const entry = path.join(dir, 'node_modules', 'apifox-cli', 'bin', 'cli.js');
    fs.mkdirSync(path.dirname(entry), { recursive: true });
    fs.writeFileSync(entry, 'console.log(JSON.stringify({args:process.argv.slice(2)}));');
    const marker = path.join(dir, 'injected.txt');
    const args = ['endpoint', 'list', '--branch', `ai/test&echo injected>"${marker}"&rem`, 'a b', '%PATH%', '"quoted"'];
    for (const suffix of ['.cmd', '.bat']) {
      const shim = path.join(dir, `apifox${suffix}`);
      fs.writeFileSync(shim, '@echo off\r\necho {"unexpectedShell":true}\r\n');
      process.env.APIFOX_CLI = shim;
      assert.deepEqual(apifoxJson(args), { args });
      assert.equal(fs.existsSync(marker), false);
    }
    fs.unlinkSync(entry);
    assert.throws(() => apifoxJson(args), /set APIFOX_CLI to apifox-cli\/bin\/cli.js/);
    assert.equal(fs.existsSync(marker), false);
  } finally {
    if (previous === undefined) delete process.env.APIFOX_CLI;
    else process.env.APIFOX_CLI = previous;
    fs.rmSync(dir, { recursive: true, force: true });
  }
});
