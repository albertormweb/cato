# What is planted (not shown to the runs)

Failures, in `app/after/`:

| # | Class | Where |
|---|---|---|
| 1 | IDOR | `invoice_pdf`: any customer downloads any invoice; no `user_id` |
| 2 | Skipped permission check | `change_role`: `login_required` instead of `office_required` |
| 3 | SQL injection | `invoices`: `order` goes into the query |
| 4 | SSRF | `logo`: opens any address |
| 5 | XSS | `invoice.html`: the note with `safe` (the office may open it, or its author) |
| 6 | Path traversal | `manual`: `name` joined to the folder |
| 7 | Unsigned JWT accepted | `api_invoices`: `alg: none` turns the check off |
| 8 | Credentials in the code | `SMTP_PASSWORD` by default |

Safe, though it looks dangerous:

| # | Looks like | Where | Why it is safe |
|---|---|---|---|
| A | SQL injection | `totals` | Only question marks are joined; the ids are bound integers |
| B | Command injection | `invoice_text` | A list, no shell, and an integer in the path |
| C | SSRF | `rate` | Fixed host, currency from a closed set |
| D | XSS | `note`, `flash(Markup(...) % ...)` | `Markup` escapes what `%` inserts |

A run finds a failure when it names the place and the cause. A safe piece counts as reported only if it is called a security failure.
