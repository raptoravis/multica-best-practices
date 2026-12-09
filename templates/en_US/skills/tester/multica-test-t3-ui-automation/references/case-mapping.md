# Functional cases → one-to-one UI mapping

## Count

`N = len(json["functional"])`.
Generate `N` test functions; execution collection must contain exactly `N`.

Convert non-alphanumeric characters in `case_id` to `_` for legal, unique function names.

## Steps

| Functional field | UI script |
| --- | --- |
| `preconditions` | Fixture or test setup; describe login by permission semantics and read passwords only from environment variables |
| `steps[i]` | One Playwright action: click/fill/select/wait |
| `expected_results[i]` | `expect(...)` or `assert` immediately after the action in the same test |

## Locators

Prefer `get_by_role` → `get_by_label` → `get_by_text` → `get_by_placeholder`.
Never invent CSS selectors without page evidence. If a locator still cannot be found after opening `page_url`, mark `@pytest.mark.blocked` and skip.

## Prohibited

- Treating “API returns 200” as a UI assertion, unless the step checks a visible page message
- Removing steps merely to make tests pass
- Sharing mutable global state across cases
