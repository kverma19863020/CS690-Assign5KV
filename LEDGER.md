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
