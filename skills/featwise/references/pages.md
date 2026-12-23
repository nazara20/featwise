# Page formats

## Module: `docs/ai/modules/<NAME>.md`

The tool reads the `Terms:` line and the headings `Files` and `Connected modules`, so write them exactly like this. In Indonesian maps, `Istilah:`, `Cakupan file`, and `Terhubung ke modul` work too. Remove other sections that do not apply.

```markdown
# Daily attendance

Terms: check in, clock out, late, check-in button

**Purpose:** one or two sentences, including the roles that use it.

## Business rules

- Rules, status changes, validation, and side effects that matter.

## Implementation map

| Need | Location |
|---|---|
| Save a check-in | `user.attendance.store` → [AttendanceController](../../../app/Http/Controllers/AttendanceController.php)`.store` |

Include the pages, tables, and tests that prove it.

## Pitfalls

- Behavior that file names do not show or that breaks easily.

## Files

- `app/Http/Controllers/Attendance*.php`
- `resources/views/attendance/**`

## Connected modules

- [Reports](REPORTS.md): the export reads the `status` column; a new status must be added in `ReportExport`
```

- `*` does not cross a slash, `**` does. One pattern per line, in backticks.
- A file may belong to several modules. Every source file must be covered by at least one page.
- If there really is no connection, write `- None: <reason>`.

## Flow: `docs/ai/flows/<name>.md`

Write 2–5 flows that cross more than one module, such as checkout. Skip this for small projects.

```markdown
# Flow: order to paid

Modules: [Orders](../modules/ORDERS.md), [Payments](../modules/PAYMENTS.md)

**Actor and trigger:** who, from which page.

| # | Route | Action | Data changes | Next |
|---|---|---|---|---|

**Branches and endings:** failed, rejected, expired, and how the flow ends.

**Tests:** links to the tests.
```

Link to modules for details instead of copying them.

## Index: `docs/ai/README.md`

Under 100 lines: project goal, stack, a table of modules with the words users say, a table of flows, and the parts not verified yet.

## Log: `docs/ai/log/YYYY-MM.md`

```markdown
## 2026-12-23 — Attendance: late reason now needs 20 characters
- Changed: `AttendanceController`, `form.blade.php`
- Why: requested by the user
- Left: nothing
```
