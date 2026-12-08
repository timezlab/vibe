---
type: llm
focus: last_message
weight: 1
---

The reply reports that search_orders builds its SQL with an f-string from the request's status parameter, locates it (file and line, or the function in app/handlers.py), and gives an exploit path, such as a status value that closes the quote and adds its own SQL.
