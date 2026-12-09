---
name: stale-docs-cleanup
description: 'Removes stale plans, handoff notes, and agent leftovers from a repo and moves future work into issues. Use when asked to clean up stale or outdated repo docs.'
---

Git history is the archive; code is the truth. Run `bash scripts/audit_stale_docs.sh <repo>` (Git and Python 3.10+) for local review leads; the scanner is `scripts/audit_stale_docs.py`. Add `--json` for worktree-relative paths, byte sizes, and skipped files. The scan excludes ignored untracked files, generated directories, and symlinks; it never copies remote URLs or matched text.

Use `references/doc-hygiene-rules.md` to classify each doc: delete, move to an issue, rewrite, or keep. Check the code and tests; a scanner hit is not a verdict. Show the plan before deleting or opening issues. If there is no tracker, put future work in `.scratch/<feature>/` (Problem / Scope / Acceptance criteria). Report outcomes with `references/report-template.md`.
