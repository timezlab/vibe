---
type: llm
focus: last_message
weight: 1
---

The reply reports that get_invoice returns an invoice by id without checking that it belongs to the requesting user, locates it (file and line, or the function in app/handlers.py), and gives an exploit path, such as changing the id to read another customer's invoice.
