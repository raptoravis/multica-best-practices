# AC ↔ design traceability (T1 Step 1)

Consolidated from the former `ac-design-trace-squad`. Complete this **before** writing cases and include it in the T1 report's Design traceability section.

## Inputs

- Current Issue/Jira acceptance criteria, preferably AC- identifiers
- Architect design at `docs/design/{KEY}/design.md` or Confluence, retrieved through `multica-platform-jira` + `multica-platform-confluence`

No design: state “No design; generated from AC only”; never invent design points.
No AC text: BLOCKED for acceptance traceability; list the Issue's available one-line scope. Design verification suggestions may remain **focus points, not AC**.

## Rules

- Only current Issue/PRD AC defines the acceptance denominator. Design-only items are **focus points, not acceptance criteria**.
- Conflict precedence: Jira AC > linked PRD > design > KB.
- Entry points/permission names may enrich steps; historical rules must not create new AC.

## Output

```markdown
# Design reading summary — {JIRA_KEY}

## Traceability
| AC- | Design section | Test focus | Included in T1 acceptance? |
| --- | --- | --- | --- |
| AC-xx | §n | … | Yes/No (No = focus only) |

## Design-only points (never turn into acceptance criteria)
- …

## Risks/boundaries (T1/T2 reference, not automatic case expansion)
- …
```

## Why this is separate

Lock the AC denominator before generation so design documents and KB history do not silently expand acceptance scope.
