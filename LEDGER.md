# Provenance Ledger

Write one entry per reviewable change, when the work is done, using exactly the schema
in HANDOUT.md. Put the prompts you typed into AI tools in `prompts/` and name the file in
the entry's `prompts` field. When a subagent did the work, name it in the `tool` field.

## Worked example (not graded; leave it here and add your entries under "My entries")

This shows the level of detail expected. The change is not part of this assignment, and
the commit SHA, date and numbers are made up.

```
## Entry 0
artifact:  commit 3f9c2ab, GET /api/health in app/routes.py (example only)
tool:      Claude Code 2.1.x, main agent, Claude Opus model, 2031-03-01
prompts:   asked for a health endpoint that returns {"ok": true}; prompts/00-health.txt
review:    read the diff. The agent also added a "version" field and a new package to
           read it from git; I rejected both because the request did not ask for them,
           and kept only the endpoint.
checks:    python -m pytest: 41 passed. python tools/check_layers.py: passed.
evidence:  request from the operations team, ticket OPS-12
risk:      no test checks the endpoint under load; not needed for this change.
```

## My entries


## Entry 1
artifact:  commit 564a066, docs/spec.md section 7 (D1 to D7, Proposed not built)
tool:      Claude Code, main agent, Claude Opus 5.5, 2026-11-27; decision wording suggested by Claude in claude.ai chat
prompts:   asked the agent to list open questions in the spec and the page; prompts/03-clarify.txt
review:    the agent listed 18 questions. Q5, Q7, Q9 and Q16 were already answered by R2, R3, R6 and section 3. Q13, Q14 and Q17 are outside the spec, so nothing is built. Q15 (concurrency) is left for ADR 0001. I chose D1 to D7 and checked that none changes sections 1 to 6. Q1 (daily_limit) went under Proposed, not built.
checks:    git diff showed only docs/spec.md section 7 changed.
evidence:  R2, R3, R4, R8, R9, R10
risk:      the decisions are not tested until Part 4.

## Entry 2
artifact:  tests/acceptance/ at tag a5-tests-locked (commit f10cc3e), evidence/permission-denied.md
tool:      Claude Code, test-writer subagent, Claude Opus 5.5, 2026-11-27
prompts:   wrote R1 to R10 tests, then a follow-up to strengthen weak tests and add boundaries; prompts/04-tests.txt, prompts/04-tests-fixes.txt
review:    checked that every error test checks status, error code and that nothing was saved, and that no test checks message text. Asked the agent to list tests relying only on section 7 decisions or unstated behavior; it removed 2 (181 to 179).
checks:    python tools/check.py tests: 179 tests, R1 to R10 covered, 0 passed (no app.main yet). The edit to set a status code to 418 was denied by the tool on every attempt; git status showed tests/acceptance unchanged.
evidence:  R1 to R10, evidence/permission-denied.md
risk:      a wrong locked test cannot be fixed; it would show up as a failure in Part 6.

## Entry 3
artifact:  commit 8f17401, app/repository.py (Task 1)
tool:      Claude Code, main agent, Claude Opus 5.5, 2026-11-28
prompts:   Task 1 of docs/plan.md; prompts/06-task1.txt
review:    read git diff: all SQL is in app/repository.py, values passed with ? placeholders, a new sqlite3 connection per call, no ORM or new package; no test or frontend file changed
checks:    python -m pytest tests/acceptance: 8 failed, 171 errors in 1.07s. python tools/check_layers.py:   L4: app/models.py is missing
evidence:  plan Task 1, R1 R2 R6 R7 R8 R10 storage
risk:      routes and service are not built yet, so most acceptance tests still fail

## Entry 4
artifact:  commit 8280f84, app/models.py, app/service.py (Task 2)
tool:      Claude Code, main agent, Claude Opus 5.5, 2026-11-28
prompts:   Task 2 of docs/plan.md; prompts/06-task2.txt
review:    read git diff: service checks R3 to R7 in the R9 order and raises errors with section 6 codes; no SQL outside repository.py; no test or frontend file changed
checks:    python -m pytest tests/acceptance: 8 failed, 171 errors in 1.03s. python tools/check_layers.py:   L4: app/routes.py is missing
evidence:  plan Task 2, R3 R4 R5 R6 R7 R8 R9
risk:      routes and create_app are not built yet, so HTTP tests still fail

## Entry 5
artifact:  commit 3f459e3, app/routes.py, app/main.py (Task 3)
tool:      Claude Code, main agent, Claude Opus 5.5, 2026-11-28
prompts:   Task 3 of docs/plan.md; prompts/06-task3.txt
review:    read git diff: routes only translate HTTP to service calls and errors to the R9 body; create_app(db_path) creates tables, seeds four rooms, serves frontend files relative to app/main.py (D7); no test or frontend file changed
checks:    python -m pytest tests/acceptance: 179 passed in 4.01s. python tools/check_layers.py: Layer check passed: L1 to L5 hold.
evidence:  plan Task 3, R1 to R10
risk:      no test sends concurrent requests (see ADR 0001)

## Entry 6
artifact:  commit ab4933e (evidence/review.md, evidence/contract-check.md) and fix commits f4aa50a 39875c5 c5cbaef 5bca1f6
tool:      Claude Code, reviewer subagent and contract-checker subagent, then main agent for fixes, Claude Opus 5.5, 2026-11-28
prompts:   ran both read-only agents side by side, then one fix prompt per accepted finding; prompts/07-reviews.txt
review:    reviewer reported 7 findings (2 blocking, 5 minor). I fixed 1 and 2 (500 on very long numeric ids), 4 (docs routes on) and 7 (message must name the field, D6). I rejected 3 (Python's own int limit), 5 (outside section 4 endpoints) and 6 (R7 race, left for ADR 0001). The contract-checker reported 1 mismatch (daily_limit on the page but not in the spec), rejected as not in the spec at that time. Every answer is in REPORT.md question 4.
checks:    after each fix: python -m pytest tests/acceptance: 179 passed. python tools/check_layers.py: passed.
evidence:  R2, R7, R8, R9, D6, evidence/review.md, evidence/contract-check.md
risk:      the read-only agents could not run tests themselves; the R7 race stayed open until ADR 0001.

## Entry 7
artifact:  commit dc05aaa, R11 in docs/spec.md, tests/acceptance/test_r11_daily_limit.py, app/
tool:      Claude Code, main agent, Claude Opus 5.5, 2026-11-28
prompts:   R11 code prompt; prompts/08-r11.txt; R11 tests drafted in claude.ai chat, prompts/08-r11-test.txt
review:    three commits in order spec, test, code. Checked every expected value in the 7 R11 tests against R11. Read the diff: count by trimmed lower-case name on the date, checked after R7, 409 daily_limit
checks:    python -m pytest: 3 failed, 183 passed in 4.07s. python tools/check_layers.py: Layer check passed: L1 to L5 hold.
evidence:  R11, R9 order
risk:      the count and the insert race the same way as R7 until ADR 0001

## Entry 8
artifact:  commit 74581e4, legacy/old_format.py refactor, tests/legacy/test_old_format.py
tool:      Claude Code, main agent, Claude Opus 5.5, 2026-11-28
prompts:   handout refactor prompt; prompts/10-refactor.txt
review:    characterization tests committed before the refactor and unchanged after it. Read the diff: type hints, docstrings, one split per field, named constants. All 27 pinned cases pass on the first try
checks:    python -m pytest: 3 failed, 210 passed in 4.18s. python tools/check_layers.py: Layer check passed: L1 to L5 hold.
evidence:  Part 10, tests/legacy
risk:      behavior that no test pins could still differ

## Entry 9
artifact:  commit 63d11aa, app/service.py GET room_id, docs/spec.md D4, REPORT.md answers, evidence/permission-denied.md
tool:      Claude Code, main agent, Claude Opus 5.5, 2026-11-28
prompts:   final check against RUBRIC.md; prompts/11-fix-negative-room.txt
review:    a final spec check found that room_id=-1 gave 422, but R2 says any integer that is not a room gives 404, and my D4 (only digits) had changed a rule, which section 7 forbids. Reworded D4 and had the agent accept an optional minus sign. Also restored the prompt and tool refusal text in evidence/permission-denied.md, which had been cut when copied
checks:    python -m pytest: 3 failed, 210 passed in 4.44s. python tools/check_layers.py: Layer check passed: L1 to L5 hold.
evidence:  R2, D4, Part 4 evidence
risk:      +1 and other unusual integer spellings are still treated as not an integer
