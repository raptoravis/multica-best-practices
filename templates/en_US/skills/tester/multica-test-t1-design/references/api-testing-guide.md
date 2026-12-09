# API testing guide

## Common Web API scenario templates

These are reference examples; the current requirement and API contract determine actual expected status codes and limits.

### 1. Login/authentication

Typical APIs: `POST /api/v1/login`, `POST /api/v1/register`, `POST /api/v1/refresh-token`.

| Scenario | Input | Expected |
| --- | --- | --- |
| Correct credentials | Valid user/password | 200 + token |
| Wrong password | Existing user, wrong password | 401 + error |
| Unknown user | Unregistered user | 401 + appropriate message |
| Empty username | Missing/empty | 400 + validation message |
| Empty password | Missing/empty | 400 + validation message |
| Excessive length | 1,000-character username | 400 + length-limit message |
| SQL injection | `admin' OR 1=1--` | Authentication fails without bypass |
| Locked account | Locked after repeated failures | 403 + lock message |

### 2. CRUD resources

Typical API: `GET/POST/PUT/DELETE /api/v1/resources/{id}`.

| Scenario | Input | Expected |
| --- | --- | --- |
| Read success | Valid ID | 200 + complete resource |
| Missing resource | Unknown ID | 404 + appropriate code |
| Invalid ID format | Alphabetic/negative ID | 400 |
| Create success | Complete valid parameters | 201 + created resource |
| Missing required field | Omitted field | 400 + field message |
| Duplicate create | Existing unique value | 409/400 |
| Update success | Valid data | 200 + updated resource |
| Update missing resource | Unknown ID | 404 |
| Delete success | Existing ID | 204/200 |
| Delete missing resource | Unknown ID | 404 |

### 3. Lists/pagination

Typical API: `GET /api/v1/resources`.

| Scenario | Input | Expected |
| --- | --- | --- |
| Defaults | Omit page/pageSize | Default first page and size |
| Explicit pagination | page=2, pageSize=10 | Correct page data |
| pageSize boundaries | Min 1 / max 100 | Correct results |
| Out-of-range size | pageSize=0 or 10000 | Contract-defined default/cap |
| Negative page | page=-1 | Contract-defined default/error |
| Sorting | sort=field, order=asc/desc | Correct order |
| Filtering | Filter parameters | Correct filtered results |
| Total count | Compare total to actual data | Consistent |
| Empty result | Non-matching filter | Empty array + total=0 |

### 4. File upload

Typical API: `POST /api/v1/upload`.

| Scenario | Input | Expected |
| --- | --- | --- |
| Success | Allowed format/size | 200 + file URL |
| Unsupported format | Disallowed .exe, etc. | 400 + format message |
| Oversized file | Above limit | 413 + size message |
| Empty file | Zero bytes | 400 + message |
| Missing file | No upload | 400 |
| Exact size boundary | Exactly at limit | Success or explicit contract-defined response |
| Special filename | Unicode, spaces, emoji | Correct handling |

## Response-field validation

For every response field:

1. **Presence**: all documented fields are returned.
2. **Type**: string remains a string, including numeric strings; number has correct integer/decimal precision; boolean is true/false rather than 0/1; array is an array rather than null; object structure is correct.
3. **Range**: values stay within permitted business limits.
4. **Boundaries**: minimum, maximum and very long strings.
5. **Missing/empty**: distinguish null, empty string and omitted fields as specified.
6. **Format**: date/URL formats and exact enum spelling.

### Example response and checks

```jsonc
{
  "code": 0,                    // number; validate all business-code enum values
  "message": "success",         // string; localized message
  "data": {
    "id": 10001,                // number; positive integer
    "name": "Test product",     // string; 1–50 characters
    "price": "99.99",           // string; avoids monetary precision loss
    "status": 1,                // number; enum 0|1|2
    "createdAt": "2026-05-31T10:00:00Z", // string; ISO 8601
    "tags": ["tag1", "tag2"],   // string array; [] permitted
    "extra": null               // object or null when absent
  }
}
```

### Example business codes

| Code | Meaning | Description |
| --- | --- | --- |
| 0 | Success | Request processed |
| 1001 | Invalid parameters | Validation failed |
| 1002 | Unauthorized | Not logged in or invalid token |
| 1003 | Forbidden | Logged in without operation permission |
| 1004 | Not found | Resource absent |
| 1005 | Conflict | Duplicate submission/existing data |
| 1006 | Server error | System exception |
| 1007 | Rate limit | Requests too frequent |
