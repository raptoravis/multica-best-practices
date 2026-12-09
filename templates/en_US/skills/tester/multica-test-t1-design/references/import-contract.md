# T1 case import contract (import_to_tracker.py)

This skill **does not ship a batch importer**: Jira plugins, TestRail, Zephyr and custom test-management platforms need different implementations. Teams provide `import_to_tracker.py` conforming to this contract.

## CLI contract

| Argument | Meaning | Constraint |
| --- | --- | --- |
| `--jira-url` | Full target requirement Issue URL | Required |
| `--input` | `test_cases.json`; see `output-format.md` | Required; **functional cases only** |
| `--suite-name` | Test suite name | **Required and unique**; generation-workflow naming rules |
| `--dry-run` | Preview without writing | Optional |
| `--manual` | Confirm each case | Optional |
| `--update-existing` | Update existing case descriptions | Optional |

Optionally return suite URL; Tester writes the Issue Relates link and updates Confluence status to Imported to JIRA.

## Hard constraints

1. Run only after explicit human import authorization, e.g. exact passphrase **“审核通过，导入 JIRA”** (review approved, import to JIRA). After Phase A Confluence publication, do not skip review or generate XMind in the same round.
2. Import each batch **once**, into **one** suite. No repeated import or second linking script.
3. Never import API cases; use Apifox + manifest.
4. Close the **Relates** loop: Story ↔ suite Task uses Relates only. Do not expand cases through Include; the requirement panel attaches the suite Task, not the Story.
5. Before import, verify JIRA Key, not-already-imported state, unique suite name and exact requirement/name correspondence.
6. After import, verify relationships against the Relates rules using a known target-platform example.

## Failure handling

- Already imported: report existing suite/case information without importing again.
- Any validation failure: stop with BLOCKED; never fabricate results.
