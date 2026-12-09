# Coverage checklist — T1 generation self-check

Use during T1 generation (`multica-test-t1-design` Step 4). T2 gap assessment uses `multica-test-t2-coverage`; this checklist does not replace its report. Inspect all applicable dimensions for each module. UI checks are qualitative; exact pixel/color values belong to designer inspection.

## Dimension 1: full scenarios

### Happy paths
- [ ] Complete core business path
- [ ] Every positive branch
- [ ] Normal page/state navigation

### Branches
- [ ] Every if branch
- [ ] Every else/else-if branch
- [ ] Every select/radio/multiselect option

### Exceptions
- [ ] Network timeout/disconnection
- [ ] Server system error (500)
- [ ] Missing data (404)
- [ ] Unauthorized/forbidden (401/403)
- [ ] Request throttling
- [ ] Third-party unavailability

### State transitions
- [ ] Forward A → B → C → D
- [ ] Rollback D → C → A
- [ ] Attempt to skip intermediate states
- [ ] Operation after terminal state

### Permissions
- [ ] Administrator
- [ ] Ordinary user
- [ ] Unauthenticated visitor
- [ ] Read-only user
- [ ] Cross-department/role visibility

### Data linkage
- [ ] List refresh after creation
- [ ] Related-field refresh after editing
- [ ] Related-data changes after deletion
- [ ] Parent/child cascade effects

### Combinations
- [ ] Combined filters
- [ ] Sorting + pagination + filters
- [ ] Batch operation + selection
- [ ] Cross-tab/page consistency

### Concurrency
- [ ] Rapid repeated submit clicks
- [ ] Operation after browser Back
- [ ] Same page in multiple tabs
- [ ] Duplicate submission

## Dimension 2: boundaries

### Numeric input
- [ ] Minimum
- [ ] Maximum
- [ ] Minimum − 1
- [ ] Maximum + 1
- [ ] Zero
- [ ] Negative values
- [ ] Decimal precision, truncation/rounding
- [ ] Scientific notation

### Strings
- [ ] Empty
- [ ] One character
- [ ] Maximum length
- [ ] Maximum + 1
- [ ] Ten times maximum length
- [ ] Whitespace only
- [ ] Special characters `!@#$%^&*()_+`
- [ ] HTML/script/image-event payloads
- [ ] SQL-injection text `' OR 1=1--`
- [ ] Unicode: emoji, Chinese, Japanese, Arabic
- [ ] Newlines

### Lists/arrays
- [ ] Empty
- [ ] One element
- [ ] Maximum count
- [ ] Maximum + 1
- [ ] High count/performance boundary

### Enums/options
- [ ] Every valid value
- [ ] Unknown value
- [ ] null/undefined
- [ ] Numeric/string type mismatch

### Dates/times
- [ ] Current time
- [ ] Past: 1970-01-01
- [ ] Future: 2099-12-31
- [ ] Leap day
- [ ] UTC+8 / UTC+0 / UTC−5
- [ ] Invalid formats/dates: 2026/13/01, 2026-02-30
- [ ] Zero timestamp
- [ ] Empty time field

### Files
- [ ] Zero-byte file
- [ ] Exactly at size limit
- [ ] Above size limit
- [ ] Unsupported format
- [ ] Special filename
- [ ] Corrupt/unreadable file
- [ ] Multiple concurrent uploads

### Pagination
- [ ] page = 1
- [ ] page = last page
- [ ] page = 0/negative
- [ ] page beyond last page
- [ ] pageSize = 1
- [ ] pageSize = maximum
- [ ] pageSize = 0/negative
- [ ] pageSize above maximum

### Requiredness
- [ ] All required fields empty
- [ ] Only some required fields supplied
- [ ] Required fields contain spaces only
- [ ] All fields omitted

### Uniqueness
- [ ] Duplicate submission
- [ ] Concurrent duplicate creation
- [ ] Update to an existing unique value

## Dimension 3: page checks

### Completeness
- [ ] Buttons exist with correct labels
- [ ] Inputs exist with correct placeholders
- [ ] Text/labels exist and are correct
- [ ] Icons/images render
- [ ] Links/navigation reach correct destinations
- [ ] No extraneous/residual elements

### Layout (against Figma, qualitatively)
- [ ] Horizontal alignment
- [ ] Vertical alignment
- [ ] Margin/padding relationships
- [ ] Relative element dimensions
- [ ] Grid/responsive layout
- [ ] List/table column layout

### Style consistency
- [ ] Font family/size/weight follow design intent
- [ ] Text color
- [ ] Background/border color
- [ ] Rounded corners
- [ ] Shadows
- [ ] Whitespace

### Element states
- [ ] Default
- [ ] Hover
- [ ] Focus
- [ ] Active
- [ ] Disabled
- [ ] Checked/selected
- [ ] Loading
- [ ] Validation error

### Page states
- [ ] Initial element defaults
- [ ] Loading indicator and disabled actions
- [ ] Empty placeholder and guidance
- [ ] Error message and retry
- [ ] Normal data
- [ ] Footer/bottom placement

### Responsive behavior
- [ ] Desktop 1920×1080
- [ ] Desktop 1440×900
- [ ] Desktop 1366×768 with usable scrolling
- [ ] Tablet 768×1024
- [ ] Mobile 375×667
- [ ] 150%/200% zoom without severe breakage

### Copy
- [ ] No spelling errors
- [ ] Terminology matches requirements
- [ ] Consistent punctuation
- [ ] Consistent date/number formats
- [ ] Clear user-facing errors rather than raw 404/Internal Server Error

### Extreme content
- [ ] Long text truncates or expands/collapses
- [ ] Long lists scroll smoothly
- [ ] Many images load without freezing
- [ ] Wide tables scroll horizontally
- [ ] Long dialog text does not break layout

### Keyboard/accessibility
- [ ] Correct Tab order
- [ ] Enter triggers primary action
- [ ] All core actions keyboard-accessible
- [ ] Image alt text
- [ ] Labels associated with inputs

### Browsers
- [ ] Current Chrome
- [ ] Current Firefox
- [ ] Current Edge
- [ ] Current Safari
- [ ] Core functionality works across required browsers

## Additional API coverage

Use contract-defined status codes; examples below are conventional, not new AC.

### Full scenarios
- [ ] Success returns correct data/business code
- [ ] Missing resource: 404 + code
- [ ] Forbidden: 403 + code
- [ ] Unauthenticated: 401 + code
- [ ] Invalid parameters: 400 + message
- [ ] Server exception: 500
- [ ] Throttling: 429

### Parameter boundaries
- [ ] Missing required parameter
- [ ] Wrong type
- [ ] Wrong format
- [ ] Empty/null
- [ ] Above maximum length
- [ ] Minimum/maximum
- [ ] Unknown enum
- [ ] Extra undefined parameters
- [ ] Missing/incorrect headers

### Response fields
- [ ] Complete fields, no unintended omissions/extras
- [ ] Correct types
- [ ] Correct date/money/URL formats
- [ ] Correct nested structure
- [ ] null / empty string / empty array semantics
- [ ] Empty/single/multiple-element arrays
- [ ] Correct page/total/pageSize
- [ ] Complete business-code enums
