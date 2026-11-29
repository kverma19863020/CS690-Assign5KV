# Assignment 5 report

Name: Ketan
Agent tool and version (Claude Code or Antigravity CLI): Claude Code, Claude Opus 5.5

Answer each question in two to five sentences, below the question, unless it asks for a
table. Point to commits, files, tests or rule IDs where you can.

## 1. Clarify (Part 3)

How many questions did the agent list? Which one, if guessed wrong, would have changed
the backend's behavior the most, and what did you decide?

## 2. Tests before the lock (Part 4)

Name one weak test you found before the lock and how you fixed it. Did any locked test
turn out to be wrong later? If so, which test, which rule, and why.

## 3. The plan (Part 5)

What did you reject from the plan, or add to "Not in this change", and why?

## 4. Review findings (Part 7)

One row for every finding in `evidence/review.md` and `evidence/contract-check.md`.

| # | Agent | Finding, in a few words | Fixed (commit SHA) or rejected (reason) |
|---|---|---|---|
| 1 | reviewer | GET room_id over 4300 digits crashes with 500 (R2, R9) | Fixed, f4aa50a |
| 2 | reviewer | DELETE id over 4300 digits crashes with 500 (R8, R9) | Fixed, 39875c5 |
| 3 | reviewer | POST room_id over 4300 digits gives invalid_request, not room_not_found | Rejected: Python's JSON parser itself refuses such integers; fixing needs an interpreter-wide limit change, and no real client sends this |
| 4 | reviewer | /docs, /redoc, /openapi.json left on | Fixed, c5cbaef |
| 5 | reviewer | unknown routes, 405 and 500 use FastAPI's default body | Rejected: not in the spec. R9 covers only section 4 endpoints, section 6 has no 405/500 codes, and the plan excludes it |
| 6 | reviewer | overlap check and insert are not one transaction (R7 race) | Rejected for now: not in the spec; decided in ADR 0001 (Part 9) |
| 7 | reviewer | fallback message does not name the field (D6) | Fixed, 5bca1f6 |
| 8 | contract-checker | page handles daily_limit, backend never sends it | Rejected: not in the spec. Listed under Proposed, not built; added in Part 8 as R11 |

## 5. The spec change (Part 8)

Did the contract checker, or any earlier step, notice that the page already handles an
error code the spec did not define? Why does a change go spec, then test, then code, in
three commits?

## 6. Where the lock stops (Part 4)

Name one way an agent could still change a locked test despite your deny rule, and what
in this assignment would catch it.

## 7. Legacy parser (Part 10)

Which odd behaviors did you pin? Did the agent's first refactor change any behavior, and
how did you find out? Before fixing one of these bugs for real, what would you check?

## 8. The agent team

What did giving each agent one job and its own tools buy you? Name one thing that went
wrong with an agent and how you caught it.

## Screenshot

`evidence/page.png` shows the page with at least one booking made through your backend.
