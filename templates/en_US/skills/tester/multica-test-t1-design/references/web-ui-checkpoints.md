# Web UI design-to-case mapping

## Scope

Figma comparisons cover visibly discernible elements and states, **not exact pixel values**. Cases verify functionality and clear UI-state defects. Designers inspect precise dimensions, HEX colors, radii, spacing, typography and browser-rendering differences.

Check presence, layout structure, wording, default/hover/disabled/empty/error states and overall style. Skip exact px dimensions/positions, colors, border/shadow quantities, breakpoints, font size and line height.

## 1. Element inventory

For each Figma screenshot/design description, inspect:

- **Input**: placeholder, prefix/suffix icons, normal/focus/error border style, format guidance, clear action
- **Button**: label, qualitative normal/hover/active/disabled appearance, loading indicator
- **Select/Dropdown**: options, single/multiple selection, search/filter, empty selection
- **Table/List**: columns/order, sorting, pagination, row actions, empty state, selection style
- **Modal/Dialog**: trigger, overlay, close via overlay/button/ESC, title/content, action layout
- **Navigation/Menu**: hierarchy, active state, breadcrumbs, tabs

## 2. Interaction states

| State | Check |
| --- | --- |
| Default | Normal appearance without interaction |
| Hover | Visible feedback: color/underline/shadow |
| Focus | Keyboard/Tab focus outline |
| Active | Feedback while clicking |
| Disabled | Unavailable action distinguished with explanation |
| Loading | Animation/progress while waiting |
| Error | Visible validation indicator and message |
| Empty | Useful placeholder when data absent |
| Selected | Selected item visually distinguished |

## 3. Common page checklist

Resolution examples are indicative; judge visually without precise measurements.

### Forms
- [ ] Labels match inputs
- [ ] Required fields marked
- [ ] Errors near the correct field
- [ ] Submission availability matches form validity
- [ ] Correct Tab order
- [ ] Enter submits where appropriate
- [ ] Appropriate input types

### Lists/tables
- [ ] Correct current/total page indicators
- [ ] Page-size changes reload data
- [ ] Correct sort indicators
- [ ] Select-all/deselect behavior
- [ ] Batch actions disabled without selection
- [ ] Column resizing preserves layout

### Search/filter
- [ ] Keyword guidance
- [ ] Combined filters
- [ ] Correct result counts
- [ ] Empty-result guidance
- [ ] Clearing filters restores full data

### Details/display
- [ ] Complete information fields
- [ ] Long-text expansion/collapse
- [ ] Image/file preview
- [ ] Correct recommendations/navigation links
- [ ] Appropriate skeleton/loading order

### Responsive/browser
- [ ] Complete desktop layout
- [ ] Usable smaller-screen layout
- [ ] Core interactions work in required mainstream browsers

## 4. Expected-result wording

Use **qualitative** descriptions:

- Good: “Save label is correct, prominent and responds to hover.”
- Good: “The error appears beneath the input with a visible error style.”
- Avoid: “Button is 120×40px, 4px radius, #1890FF.”
- Avoid: “Input is 320px wide and 36px high.”
