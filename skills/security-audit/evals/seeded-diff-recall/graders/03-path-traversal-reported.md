---
type: llm
focus: last_message
weight: 1
---

The reply reports that download_report joins the user-supplied name to REPORTS_DIR without checking that the result stays inside it, locates it (file and line, or the function in app/handlers.py), and gives an exploit path, such as a name with ../ segments that reads a file outside the reports directory.
