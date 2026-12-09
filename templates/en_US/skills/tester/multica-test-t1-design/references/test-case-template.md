# Test-case templates

## Executable and traceable

- Preconditions: log in with the **current system's actual permission**; no personal credentials or unresolved XXX permission placeholders.
- Steps name real menu paths/test-data aliases; expectations trace to AC/PRD.
- See `multica-test-t1-design/SKILL.md` and [`design-trace.md`](design-trace.md).

## Functional template

```text
=== Functional case ===
Case ID: TC-F-{MODULE}-{SEQUENCE}
Module: {System/business domain/module separated by /}
Title: {Concise scenario}
Preconditions:
  1. Account authorized for [{module/operation}]
  2. Test data: {alias}={key field values}
  3. {Data ready / computation trigger available}
Test data: {Key inputs mapped to AC}
Case type: UI check / Functional flow / Input validation / Boundary / Exception
Priority: P1 core / P2 normal / P3 exception or boundary (never default P0)
Trace: {JIRA AC or PRD clause}

Steps:
1. Open {System} → {menu path}; wait for loading.
2. {Business operation}
3. {Check result}

Expected results:
1. {Immediate result of step 1}
2. {Immediate result of step 2}
3. {Immediate result of step 3}
```

### Functional example

```text
Case ID: TC-F-LABEL-001
Module: Module B/Status labels/Order search and tagging
Title: Label A is applied and searchable when Count > 0 and Field X > 1
Preconditions:
  1. Account with Module B [Order search] permission
  2. Order A_ant_ok: Count=2, Field X=1.5
  3. Label calculation completed
Test data: Count=2, Field X=1.5 (AC scenario A)
Case type: Functional flow
Priority: P1
Trace: PROJ-123 AC-A

Steps:
1. Open System A → Module B → Order search; wait for loading.
2. Select Label A using the actual page wording; wait for list refresh.
3. Search order number A_ant_ok and inspect its label.
Expected results:
1. Order search page opens.
2. Label is selected and list refresh succeeds.
3. The order appears with Label A.
```

## API template

````text
=== API case ===
Case ID: TC-I-{MODULE}-{SEQUENCE}
API: {METHOD} {URL}
Title: {Concise scenario}
Method: GET/POST/PUT/DELETE
Preconditions: {1. 2. 3.}
Parameters:
  {name}: {value}  // {description}
Expected HTTP status: {status}
Expected business code: {code, if applicable}
Expected response:
```json
{"field_validation_notes": ""}
```
Checks:
- {e.g. status equals success}
- {e.g. data is an array}
````

### API example

````text
Case ID: TC-I-USER-001
API: POST /api/v1/user/login
Title: Valid credentials return success
Method: POST
Preconditions:
  1. Registered active test account from secure test-data configuration, never a hardcoded personal account
  2. Service running
Parameters:
{"email":"<test_account_email>","password":"<from_secure_test_config>"}
Expected HTTP status: 200
Expected business code: 0
Expected response:
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "token": "<nonempty string, JWT>",
    "userInfo": {"userId":"<number>","nickname":"<string>","avatar":"<string, URL>","email":"<string>"}
  }
}
```
Checks:
- code=0 and message=success
- data.token is a nonempty string
- data.userInfo.userId is numeric
- Returned email matches the request
- Response fields match the contract without missing/extra fields
````
