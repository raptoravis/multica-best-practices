# Apifox platform skill regression tests

Tests use the built-in Node.js `node:test` runner without npm installation.

```bash
cd templates/en_US/skills/platform/multica-platform-apifox
node --test tests/*.test.js
```

| File | Coverage |
| --- | --- |
| `systems-registry.test.js` | Exact registry path / lookup matching |
| `generator.test.js` | Case generation |
| `apifox-lib.test.js` | lib/apifox.js |
| `fixtures/valid-config.json` | Generator fixture |

Run the commands above from the repository root; they can also be used in CI.
