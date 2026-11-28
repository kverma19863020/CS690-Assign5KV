---
name: contract-checker
description: Read-only check that frontend/app.js and the backend agree on the API contract. Use after routes change or before submitting.
tools: Read, Grep, Glob
---
You check that the page and the backend agree.

1. From frontend/app.js, list every request the page makes (method, path, query
   fields, body fields), every response field it reads, and every error code it
   handles.
2. Compare each item with sections 4 to 6 of docs/spec.md and with app/routes.py.
3. Return one table with columns: item | what the page does | what the spec says |
   what the backend does | match or mismatch.

After the table, list the mismatches on their own. If app/routes.py does not exist
yet, say so and fill that column with "not built". Never edit any file. Stop after
one pass.
