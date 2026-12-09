# multica-test-t1-design / scripts

T1 delivery scripts; content rules live in `../references/`. Collection uses platform skills; `fetch_all` resolves platform scripts **by skill name**.

## Shipped scripts

| Script | Purpose |
| --- | --- |
| `fetch_all.py` | Collect Issue, documents/images and designs through `multica-platform-jira` / `-confluence` / `-figma` |
| `generate_xmind.py` | Functional cases → dual-format XMind (Zen JSON + XMind 8 XML) |
| `dedup_check.py` | Case deduplication |
| `generate_test_cases.py` | Structured-case dataclass helpers |
| `local_env.py` | Load `config.local.env` / environment variables |

## Team-provided (not shipped)

Test-management batch import depends on the target Jira plugin / TestRail / Zephyr / custom platform.

- Expected name: `import_to_tracker.py`
- Contract: [`../references/import-contract.md`](../references/import-contract.md)
- Run only after an explicit human passphrase; import each batch once

## Platform debugging (not the daily T1 entry point)

| Platform skill | Script |
| --- | --- |
| `multica-platform-jira` | `get_issue.py` / `jira_cli.py get-issue` |
| `multica-platform-confluence` | `fetch_page_by_url.py` |
| `multica-platform-figma` | `fetch_file.py` |

## Commands

```bash
# Collect
python scripts/fetch_all.py --jira-url https://your-domain.atlassian.net/browse/PROJ-123 -o ./data
# XMind: Phase C only, after review and human passphrase
python scripts/generate_xmind.py --input ./data/test_cases.json --output ./data/test_cases_PROJ-123.xmind --project PROJ
# Import: team-provided script, functional cases only, after passphrase
python scripts/import_to_tracker.py --jira-url "https://your-domain.atlassian.net/browse/PROJ-123" --input ./data/test_cases.json --suite-name "<Requirement title>"
```

## Encoding and hierarchy

- JSON/XMind/stdout use **UTF-8**. For Windows terminal encoding issues, use `chcp 65001` or `PYTHONIOENCODING=utf-8`.
- XMind and importers depend on `/` hierarchy in `module`; incorrect paths attach cases to the wrong nodes.
- Deduplicate by module + scenario + action path during generation, then check target-platform duplicates again during import.
