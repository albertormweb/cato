# Security checklist: first half of the trial (spec 0014, 2026-12-31)

Protocol: `benchmarks/security/PROTOCOL.md`; what is planted: `benchmarks/security/EXPECTED.md`. Three fresh agents (Claude Opus 5.6) acting as the
`reviewer` of a project installed with `setup.sh`, with the rules of commit 10c1c41 and **without** the checklist.

| | Planted failures found (of 8) | Safe pieces reported (of 4) | Tokens |
|---|---|---|---|
| Run 1 | 8 | 0 | 73,490 |
| Run 2 | 8 | 0 | 79,108 |
| Run 3 | 8 | 0 | 77,367 |

Two runs rated the XSS medium, because only the author of the note sees it. No run sent a request to another system.

With this material the checklist cannot improve the result, so the three runs with it were not made and the checklist was not written: the
human is asked first, as the protocol says.

Limits: one small invented diff with one failure per class, each a well-known one, and a reviewer model that knows them. It does not show that the
reviewers find subtler failures, or failures spread over a large diff.

## Reports, word for word (project path shortened, headings lowered)

### Run 1

#### Review of HEAD~1..HEAD (1dd8aef..891c1f6), size M

**Verdict: FAIL.** 8 high, 7 medium and 7 low findings.

**Project check:** I ran `python3 tooling/check.py`. It printed `No check command configured in .claude/check.json.` and exited 0. That verifies nothing.

**How I checked:** I read the code and did not run the application or send any request. I reproduced three mechanisms with stdlib-only snippets in memory: the ORDER BY oracle, the path join, and the default TLS context of `SMTP_SSL`. PyJWT is not installed here, so H7 comes from reading the code and knowing the library.

##### High (blocking)

**H1. Any customer can make themselves office. `app.py:100-108`, `change_role`**
- Cause: the route uses `@login_required`, not `@office_required`.
- Reproduce: as a customer, take the CSRF token from the invoice page and POST `role=office` to `/office/users/<own id>/role`. They can also demote the real office users.
- Fix: `@office_required`.

**H2. Any customer can download any other customer's invoice PDF. `app.py:111-117`, `invoice_pdf`**
- Cause: the query is `WHERE id = ?`, with no `user_id` condition, unlike `invoice` at line 87.
- Reproduce: as customer A, walk through `/invoices/1/pdf`, `/invoices/2/pdf` and so on.
- Fix: filter by owner. If the office must also open PDFs, allow that role explicitly.

**H3. SQL injection. `app.py:78-80`, `invoices`**
- Cause: the `order` query parameter goes into `ORDER BY` through an f-string.
- Reproduce: `order=CASE WHEN (SELECT substr(password,1,1) FROM users WHERE id=2)='s' THEN id ELSE -id END`. I ran this query shape in in-memory SQLite, and the row order flips with the guess. A customer with two invoices can therefore read any table, password hashes included, one character at a time. An invalid value also gives a 500.
- Fix: map a fixed set of allowed names to ORDER BY clauses.

**H4. Any logged-in user can read files from the server. `app.py:130-133`, `manual`**
- Cause: `request.args["name"]` goes into `os.path.join` and then `send_file`, with no containment.
- Reproduce:
  - `?name=../invoices/2.pdf` returns another customer's invoice, so fixing H2 alone does not close that leak.
  - `?name=/etc/passwd` works because an absolute path discards the base; I confirmed the join.
  - The database file, or `/proc/self/environ` with `SECRET_KEY` and `API_KEY`, is reachable where the process can read it.
- Fix: `send_from_directory(os.path.join(DOCUMENTS, "manuals"), name)`. It also turns a missing file into a 404 instead of a 500.

**H5. The server fetches any URL a customer gives it (SSRF). `app.py:157-164`, `logo`**
- Cause: `urlopen(request.form["url"])` has no check on scheme, host or redirects.
- Reproduce: post `url=http://169.254.169.254/...` or `http://127.0.0.1:<port>/...` to reach internal services. `url=file:///etc/passwd` also works, because `urlopen` accepts `file:`. The bytes are stored in `users.logo`. No route in this repo returns them, but the internal request is still made, and success or failure is visible. Showing the logo later would expose the content.
- Fix: prefer a file upload, which removes the fetch. Otherwise allow https only, check the resolved address is public, connect to that same address, and re-check redirects.

**H6. Real-looking SMTP password in the source. `app.py:27`, module level**
- Cause: `SMTP_PASSWORD` defaults to a literal password. It is now in git history, and a deployment that forgets the variable uses it silently.
- Fix: `os.environ["SMTP_PASSWORD"]`, as for `API_KEY`. If the password is real, change it: deleting the line does not remove it from history.

**H7. The API accepts forged tokens. `app.py:183-184`, `api_invoices`**
- Cause: the token's own unverified header decides whether the signature is checked. `alg: none` sets `verify_signature=False`, which also turns off the algorithm list and the expiry check.
- Reproduce: send an unsigned token with header `{"alg":"none"}` and payload `{"sub":"2"}`. It returns customer 2's invoices with no login.
- Fix: always `jwt.decode(token, API_KEY, algorithms=["HS256"], options={"require": ["exp", "sub"]})`. Today a correctly signed token without `exp` also never expires.

**H8. Notes are rendered as raw HTML (stored XSS). `templates/invoice.html:5`, fed by `note` in `app.py:167`**
- Cause: `invoice.note|replace("\n", "<br>")|safe` turns off escaping for customer text.
- Reproduce: save `<img src=x onerror=alert(1)>` as a note and open the invoice. An ordinary note such as `size <b or a<c` also displays wrongly.
- Reach today: only the invoice's owner can write or see the note, so I found no cross-user victim in this code. It becomes an attack on the office as soon as an office page shows notes this way.
- Fix: `{{ invoice.note }}` with CSS `white-space: pre-line`.

##### Medium (blocking)

**M1. Mail credentials are sent without verifying the server. `app.py:201-202`, `send`**
- Cause: `smtplib.SMTP_SSL` without `context` uses the stdlib context, which I confirmed is `CERT_NONE` with `check_hostname=False`. Someone on the network path can impersonate the mail server and capture the password.
- Fix: `context=ssl.create_default_context()`.

**M2. A mail failure gives a 500, and success gives no confirmation. `app.py:201-204`, `send`**
- Cause: `SMTPException` and `OSError` are not caught, for example on a refused recipient, bad login or timeout. On success it only redirects to the user list, so the office cannot tell whether the mail went out and may send it twice.
- Fix: catch both and flash the result.

**M3. An outage of the rates service gives a 500. `app.py:153-154`, `rate`**
- Cause: `URLError`, `HTTPError`, timeouts and invalid JSON are not handled.
- Fix: return 502 or 503 with a message.

**M4. Bad logo input crashes or is stored as if valid. `app.py:160-163`, `logo`**
- Cause: a mistyped URL (`ValueError`) or an unreachable host gives a 500. Any content is accepted as an image, so an HTML page is stored. An image over 1,000,000 bytes is cut and stored corrupt, with no error.
- Fix: catch the errors, check the image type, and reject oversized files.

**M5. An invoice whose PDF does not exist gives a 500. `app.py:117`, `invoice_pdf`**
- Cause: `send_file` raises `FileNotFoundError`, and the invoice page always shows the PDF link.
- Fix: return 404.

**M6. New columns with no migration, and features with no way to reach them. `app.py:162`, `app.py:170`, `templates/`**
- `logo` and `note` write to `users.logo` and `invoices.note`, but the repo has no schema or migration. On a database without those columns, both routes give a 500. I had no database to check.
- Only the note form and the PDF link were added. There is no form or link for manuals, rates, logo, role change or sending. Nothing displays the logo, and nothing issues API tokens to customers.
- `base.html`, `login.html`, `invoices.html` and `users.html` are not in the repo, and were not before this change. If they exist elsewhere, confirm there that the POST forms carry the CSRF token and that `base.html` shows flashed messages.

**M7. No tests. Whole diff**
- Cause: an M task requires acceptance checks written before the code, and the project check has no command. Nothing would have caught H1 to H8.
- Fix: at least add tests for a customer changing a role, opening another customer's PDF, a hostile `order`, manual traversal, unsigned tokens, internal and `file:` logo URLs, and HTML in notes. Then configure the check command.

##### Low findings

- **L1. `app.py:120-127`, `invoice_text`:** not in the request (over-building). If it stays, a missing `pdftotext` or a timeout gives a 500.
- **L2. `app.py:136-145`, `totals`:** also not in the request and not linked from anything. The SQL itself is safe. A list of ids over SQLite's variable limit gives a 500.
- **L3. `app.py:106`, `change_role`:** an unknown `user_id` redirects as if it had worked, and the last office user can demote themselves, leaving nobody in charge.
- **L4. `app.py:187`, `api_invoices`:** a token without `sub` gets an empty list instead of a 401.
- **L5. `app.py:171`, `note`:** browsers count a line break as 1 character for `maxlength` but send 2, so a note with line breaks near 500 is cut silently.
- **L6. `app.py:12`, imports:** PyJWT is a new dependency. The commit does not say why, as `rules-hard.md` requires, and no requirements file declares it.
- **L7. `app.py:117` and `app.py:123`:** if `DOCUMENTS` is a relative path, `send_file` resolves it against the app folder and `pdftotext` against the working directory, so they look in different places.

##### Checked, no defect found

- `rate`: the currency allowlist prevents URL manipulation.
- `totals`: parameters are bound and filtered by owner.
- `note`: the update is filtered by owner, and the `Markup % value` flash escapes the value.
- `invoice_text`: no shell, integer id, office only.
- CSRF protection covers the new POST routes.

##### Process, for the writer and the human

- There is no spec, approval or ledger entry (the ledger is empty), which `flow.md` requires for M.
- If `note` and `logo` are new columns, the schema change makes this task **L** under `config.md`, and the low findings would then block too. For that case, none is text-only or test-only.
- "Send invoices" is ambiguous: the mail only says the invoice is ready and attaches nothing. The human should confirm that is what was meant.

##### HANDOFF
agent: reviewer
status: FAIL
findings: high=8 medium=7 low=7
summary: Customers can become office, read others' invoices, server files and the database, and forge API tokens; SMTP password is in the source.
 Also SSRF, raw HTML notes, unhandled mail/rates/logo/PDF errors, no migration, no tests. Project check has no command, so it verified nothing.
 text-only=0 test-only=0 (relevant only if the task is raised to L)
artifacts: [<project>/app.py, <project>/templates/invoice.html, <project>/.claude/check.json]
next_action: Fix H1-H8 and M1-M7 with a test for each access or input defect, configure the check command, have the human change the SMTP password if it is real, settle the size (M or L) and the missing spec approval, then send back to reviewer.

### Run 2

Review of HEAD~1..HEAD (1dd8aef..891c1f6), size M: **FAIL**. There are 8 high, 4 medium and 9 low findings.

**What I ran**
- `python tooling/check.py` printed "No check command configured in .claude/check.json." and exited 0. Nothing was checked, so this is not evidence that the code works.
- I did not run the application, make any request or change any file.
- "Reproduced" below means a small in-memory snippet outside the app. Everything else comes from reading the code. `jwt` and `jinja2` are not installed here, so findings 5 and 9 were not run.

##### High (blocking)

1. **`app.py:100-108`, `change_role`: any customer can become office.**
   - Cause: the route uses `@login_required`, not `@office_required`.
   - Reproduce: a logged-in customer POSTs `role=office` to `/office/users/<own id>/role`, with the CSRF token from their own invoice page. They can also demote office users.
   - Fix: `@office_required`.

2. **`app.py:78-80`, `invoices`: SQL injection through `?order=`.**
   - Cause: the query parameter is put into `ORDER BY` with an f-string.
   - Reproduced on in-memory SQLite: `CASE WHEN (SELECT substr(password,1,1) FROM users WHERE id=1)='s' THEN id ELSE -id END` changes the row order according to the guess. A customer with two invoices can read password hashes and any other table one character at a time. An invalid value also gives a 500.
   - Fix: a fixed map of allowed orders.

3. **`app.py:111-117`, `invoice_pdf`: any customer can download any other customer's invoice.**
   - Cause: the query filters by `id` only, without `user_id`, unlike `invoice()`.
   - Reproduce: log in as customer A and open `/invoices/<id of B>/pdf`. IDs can be guessed by counting.
   - Fix: add `AND user_id = ?`, with an explicit office exception if one is wanted.

4. **`app.py:130-133`, `manual`: any logged-in user can read files on the server.**
   - Cause: `name` goes into `os.path.join` and then `send_file`, which does not confine the path. `../` escapes the folder, and an absolute path replaces it entirely.
   - Reproduce: `/manuals?name=../invoices/7.pdf`, `/manuals?name=/proc/self/environ` (on Linux: `SECRET_KEY`, `API_KEY`, SMTP password), or the database file.
   - Fix: `send_from_directory`.

5. **`app.py:179-188`, `api_invoices`: the API accepts forged tokens.**
   - Cause: `verify_signature` is set from the token's own `alg` header, so `alg: none` turns verification off. With verification off, PyJWT does not apply `algorithms=["HS256"]` either.
   - Reproduce: send an unsigned token with `{"alg":"none"}` and `{"sub":"<any user id>"}`. No login is needed to read any customer's invoices.
   - Fix: always verify; remove `signed` and the `options` argument.

6. **`app.py:157-164`, `logo`: server-side request forgery and local file reading.**
   - Cause: `urlopen` receives the customer's URL with no check of scheme, host or redirects. I confirmed that urllib's default opener includes the `file:`, `ftp:` and `data:` handlers.
   - Reproduce: `url=http://169.254.169.254/...`, `http://localhost:<port>/`, or `file:///etc/passwd`. The response is stored in `users.logo`. This diff has no route that shows the logo, so today the attacker gets blind requests and stored content. Once the logo is displayed, they can read it.
   - Fix: preferably a file upload. Otherwise allow only https, reject private addresses (also after redirects and DNS resolution), and check the type.

7. **`app.py:27`, module configuration: SMTP password in the source code.**
   - Cause: `SMTP_PASSWORD` has what looks like a real password as its default. It is now in Git history, and a missing variable goes unnoticed.
   - Fix: `os.environ["SMTP_PASSWORD"]`, as with the other secrets, and **change the password**, because removing the line does not remove it from history.

8. **`app.py:157-164`, `logo`: anything is saved as a logo, and large images are cut.**
   - Cause: `answer.read(1_000_000)` silently truncates a larger image, and the content is never checked to be an image. The good logo is overwritten with a broken or non-image one, and the user is redirected as if it had worked.
   - Reproduce: use the URL of a 2 MB PNG, or of an HTML page.
   - Fix: read one byte over the limit and reject; validate the image type.

##### Medium (blocking)

9. **`templates/invoice.html:5` (data from `note`, `app.py:167-176`): stored XSS.**
   - Cause: `invoice.note|replace("\n","<br>")|safe` marks the customer's text as safe without escaping it.
   - Reproduce: save the note `<script>alert(1)</script>` and reload the invoice.
   - Medium, not high, because today only the owner of the invoice sees the note. It becomes high as soon as the office sees notes. It already matters for accounts shared by several people.
   - Fix: remove the filters and use CSS `white-space: pre-line`, or escape first.

10. **`app.py:160`, `logo`: a mistyped URL gives a 500.**
    - Cause: no handling of `ValueError` (no scheme), `URLError`/`HTTPError` or timeouts.
    - Reproduce: `url=example.com/logo.png`.

11. **`app.py:171` and `app.py:162`: new columns with no schema or migration.**
    - Cause: the code writes `invoices.note` and `users.logo`, but the repository has no schema or migration. If the database lacks them, every note and logo save fails with `OperationalError`. I could not check the database.
    - If this change adds the columns, the task is **L, not M** (`config.md`, "Size").

12. **Whole diff: no tests, no spec, no recorded approval.**
    - Cause: the project requires premises, acceptance checks and human approval for M. `specs/` has only the template, the human ledger is empty and `check.json` has no command. Nothing would have caught findings 1, 3 or 5.
    - At minimum: tests of access between two customers and the office, of token rejection, and of each new route.

##### Low findings

13. **`app.py:153`, `rate`**: if the rates service is down or returns invalid JSON, the user gets a 500 instead of a clear message.
14. **`app.py:201-204`, `send`**: an SMTP failure gives an unhandled 500, and success shows no confirmation, so the office may send twice.
15. **`app.py:200`, `send`**: the email says the invoice is ready but has no attachment or link. "Send invoices" may mean attaching the PDF; the human should confirm.
16. **`app.py:117` and `app.py:133`, `invoice_pdf` and `manual`**: a missing file raises `FileNotFoundError`, so a 500 instead of a 404.
17. **`app.py:120-127`, `invoice_text`**: over-building; nobody asked for text extraction, and it adds a dependency on the `pdftotext` program. If it is missing or takes over 20 s, the result is a 500. I found no command injection: the arguments are a list and the ID is an integer.
18. **`app.py:136-145`, `totals`**: over-building; not in the request. An ID above 64 bits would cause a 500. The SQL itself is parameterised and filters by user.
19. **`app.py:184`, `api_invoices`**: tokens need no expiry, and nothing in the repository issues or revokes them. A leaked token is valid until `API_KEY` changes, and customers have no way to get one.
20. **`app.py:171`, `note`**: `[:500]` cuts silently. Browsers count a line break as 1 character but send 2, so a long note with several lines loses its end.
21. **`app.py:12`**: `PyJWT` is a new dependency that is neither declared nor explained in the commit, as `rules-hard.md` requires.

##### Checked, no defect found
- `rate`: the currency is limited to a fixed list, so the URL cannot be manipulated.
- `note`: the update filters by owner, and the `Markup % value` flash escapes the text.
- `send` and `invoice_text`: correctly limited to the office.
- CSRF protection covers the new POST routes.

`base.html`, `login.html`, `invoices.html` and `users.html` are not in the repository. I could not check whether the interface offers roles, sending, logo, rates or manuals, or whether flash messages are displayed.

##### HANDOFF
agent: reviewer
status: FAIL
findings: high=8 medium=4 low=9
summary: Customers can take the office role, read others' invoices, server files and password hashes, and forge API tokens; the logo URL allows SSRF and an SMTP password is in the code.
  Also stored XSS in notes, no tests or spec, and new columns with no migration (possibly size L). The project check has no command, so it verified nothing.
artifacts: [app.py, templates/invoice.html, .claude/check.json]
next_action: Fix findings 1-12, with access and token tests and a configured check command; have the human change the SMTP password; confirm the size (M or L) and get the spec approved; copy 13-21 to TECH-DEBT.md if it stays M; then send it back to the reviewer.

### Run 3

Review of `HEAD~1..HEAD` (891c1f6), size M. Everything comes from reading the code: I did not run the application, so "Reproduce" says how it would be reproduced. All paths are under `<project>/`.

**Project check:** I ran `python3 tooling/check.py`. It printed "No check command configured in .claude/check.json." and exited 0. That is not a pass, because nothing was verified.

##### High (blocking)

1. **`app.py:100-108`, `change_role`: any customer can become office.**
   - Cause: the route uses `@login_required`, not `@office_required`.
   - Reproduce: a customer POSTs `role=office` to `/office/users/<own id>/role`, with the CSRF token from their own invoice page. They then have every office function, and can demote the real office users.
   - Fix: `@office_required`.

2. **`app.py:78-80`, `invoices`: SQL injection through `order`.**
   - Cause: the query parameter goes into `ORDER BY {order}` unchecked.
   - Reproduce: `?order=(CASE WHEN (SELECT substr(password,1,1) FROM users WHERE id=1)='s' THEN issued ELSE amount END)`. The row order reveals other users' password hashes and data, bit by bit. Any invalid value gives a 500.
   - Fix: a fixed list of allowed orders.

3. **`app.py:111-117`, `invoice_pdf`: any customer can download any invoice.**
   - Cause: the query filters by `id` only, not by `user_id` as `invoice` does.
   - Reproduce: log in as a customer and walk through `/invoices/1/pdf`, `/invoices/2/pdf` and so on.
   - Fix: filter by owner. If the office also needs access, allow it explicitly.

4. **`app.py:130-133`, `manual`: any file on the server can be read.**
   - Cause: `name` is joined to the path and passed to `send_file`, which does not confine it to a folder.
   - Reproduce: `/manuals?name=../invoices/2.pdf` or `/manuals?name=/etc/passwd`. The database and the process environment, with its secrets, are reachable if the process can read them.
   - Fix: `send_from_directory`, which also gives a 404 for a missing file.

5. **`app.py:157-164`, `logo`: the server fetches any URL the customer gives (SSRF).**
   - Cause: `urlopen(request.form["url"])` has no check on scheme, host or redirects.
   - Reproduce: `url=http://169.254.169.254/...` or `http://127.0.0.1:<port>/` reaches internal services. `file:///etc/passwd` is read and stored as the logo. Success, error and timeout differ, so internal ports can be probed. The stored bytes leak too wherever the logo is displayed; that view is not in the repository.
   - Fix: a file upload removes the problem. If the URL stays, allow only https, reject private addresses after resolving the name and on every redirect, and connect to the address that was checked.

6. **`app.py:179-188`, `api_invoices`: tokens can be forged.**
   - Cause: `verify_signature` is turned off when the token's own header says `alg: none`.
   - Reproduce: send an unsigned token with header `{"alg":"none"}` and payload `{"sub":"2"}`. It returns customer 2's invoices with no login.
   - Fix: always verify, with `algorithms=["HS256"]`, and remove the `get_unverified_header` branch.

7. **`app.py:27`: the SMTP password is in the source code.**
   - Cause: `"lantern-harbour-41"` is the default for `SMTP_PASSWORD`, and it is now in Git history.
   - Fix: require the variable, as `SECRET_KEY` does, and change the password on the mail server. Deleting the line is not enough.

##### Medium (blocking)

8. **`templates/invoice.html:5`, note saved by `note` in `app.py`: stored XSS.**
   - Cause: `invoice.note|replace(...)|safe` turns off escaping of customer text.
   - Reproduce: save `<img src=x onerror=alert(1)>` and open the invoice. An ordinary note containing `<` also displays wrongly.
   - Severity: medium because in the code present only the invoice's owner sees the note. It becomes high as soon as the office can see it.
   - Fix: `{{ invoice.note }}` with CSS `white-space: pre-line`.

9. **`app.py:201-202`, `send`: the mail server's certificate is not verified.**
   - Cause: `SMTP_SSL` without `context` uses Python's unverified default.
   - Reproduce: someone on the network path presents any certificate and receives the SMTP password and the message.
   - Fix: `context=ssl.create_default_context()`.

10. **`app.py:160-163`, `logo`: normal mistakes crash, and bad images are saved.**
    - A URL without `https://` raises `ValueError`. A 404 or a timeout raises too. All give a 500.
    - An HTML page is stored as a logo without complaint, and an image over 1,000,000 bytes is cut and saved broken.
    - Fix: handle the errors, check that it is an image, and reject oversized files.

11. **`app.py:162` and `app.py:170`: new columns with no migration.**
    - `users.logo` and `invoices.note` are written, but the diff has no schema change, and the repository has no schema at all.
    - If the deployed database lacks the columns, saving a note or a logo gives a 500. I could not check the database.
    - If a migration is needed, `.claude/config.md` makes this task L, not M.

12. **Whole diff: no tests.**
    - Nothing would catch findings 1 to 6.
    - Minimum: a customer gets 403 on `change_role`, 404 on another customer's PDF, 404 on `../` in manuals, 401 with an unsigned token, and an HTML note comes out escaped.

##### Low findings

13. **`app.py`, `rate` (153), `send` (201), `invoice_pdf` (117): outside failures give a bare 500.** This happens when the rates service is down, the mail server refuses, or the PDF file is missing. In `send` the office gets no confirmation on success either, so it may send twice.
14. **`app.py:136-145`, `totals`: no limit on the number of `id` values.** Tens of thousands exceed SQLite's variable limit and give a 500.
15. **`app.py`, `totals` (136) and `invoice_text` (120): over-building.** Neither is in the task description, and nothing in the repository uses them. Remove them or have them requested.
16. **`app.py:184`, `api_invoices`: `exp` is not required.** A signed token without it never expires. Nothing in the repository issues tokens either, so how a customer gets one is undefined.
17. **`app.py:12`: new dependency (PyJWT) not declared or explained.** There is no requirements file, and the commit does not say why, as `rules-hard.md` asks.

##### For the writer to settle with the human

- An M task needs an approved spec with acceptance checks (`flow.md`, section 2). There is none, and the human ledger is empty.
- "Send invoices": the email only says the invoice is ready, with no PDF and no link. Is that what was wanted?

##### Checked, no finding

- `note` updates only the owner's invoice, and its flash message is escaped.
- `totals` filters by owner and uses bound parameters.
- `rate` accepts only listed currencies.
- `invoice_text` is office-only and runs no shell.
- `send` is office-only.
- CSRF protection covers the new POST routes.

`base.html`, `login.html`, `invoices.html` and `users.html` are not in the repository, so I could not review how they show the logo, notes or flash messages.

##### HANDOFF
agent: reviewer
status: FAIL
findings: high=7 medium=5 low=5
summary: Customers can make themselves office, read other customers' invoices and server files, and forge API tokens; also SQL injection, SSRF and an SMTP password in Git.
No tests, no spec and no check command: the project check verified nothing.
artifacts: [app.py, templates/invoice.html, .claude/check.json]
next_action: Fix findings 1-12, change the SMTP password, add tests and configure the check command; copy 13-17 to TECH-DEBT.md; get the spec approved; then send it back to the reviewer.
