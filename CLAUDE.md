@AGENTS.md


## 5. Delegating to Codex

The Codex CLI (`codex`, signed in via ChatGPT) is installed on this machine. Codex reads `AGENTS.md`
and `.codex/config.toml` on its own, so do not repeat project rules in your briefs.

**You are the orchestrator.** You plan, delegate, and verify the result yourself before reporting
to the user. Codex's output is input to your judgment, never a final answer.

### What to delegate

Delegate to Codex when the task is:
- **Independent review**: a second opinion from a different model on a diff, especially backend,
  CSV validation, and the no-future-data rule of the ML pipeline.
- **Well-specified implementation** with a clear spec and files that do not overlap with your work
  (e.g. add an endpoint, write tests from a spec).
- **Mechanical multi-file work**: refactors, or fixing many ruff/mypy errors in bulk.
- **Stubborn debugging**: you have already tried 2 approaches and neither worked.

Keep for yourself:
- Planning, task breakdown, and architecture decisions.
- UI/UX and design work, and any Vietnamese user-facing copy.
- Anything that needs a question to the user, or depends heavily on this conversation's context.
- Small jobs of a few commands (writing the brief costs more than doing it).
- The final verification: read the diff, run the tests, report.

### How to call it

Pass the prompt via stdin, write Codex's final message to a file in this session's scratchpad
(`$SCRATCH` below stands for that path), and run it in the background (`run_in_background`),
because one run can take several minutes.

```bash
# Review uncommitted changes (read-only)
codex exec review --uncommitted -o "$SCRATCH/codex-review.md"

# Read-only question or analysis
cat "$SCRATCH/brief.md" | codex exec -s read-only --ephemeral --color never -o "$SCRATCH/codex-out.md" -

# Implementation: only after the user approved delegating file writes
cat "$SCRATCH/brief.md" | codex exec -s workspace-write --color never -o "$SCRATCH/codex-out.md" -

# Continue the previous session (do not use --ephemeral on the first run)
codex exec resume --last -o "$SCRATCH/codex-out.md" "Follow-up question..."
```

Write each brief to a file. It must stand on its own and include:
- The goal.
- Files and directories Codex may touch, and files it must not touch.
- The definition of done: concrete test commands (for the backend, see `FRESYN-backend/README.md`).
- Explicit rules: do not commit or push, answer in Vietnamese, and list the files changed and
  commands run.

### Safety rules

- Default to `-s read-only`. Use `workspace-write` only for file writes the user has approved.
  Never use `danger-full-access` or any `--dangerously-bypass-*` flag.
- Never let Codex and you edit the same file. For large or parallel writes, add `--worktree`.
- Never put secrets, `.env` values, or a real store's sales data in a brief.
  `FRESYN-backend/.env` holds `DATABASE_URL`, so any brief that runs tests must tell Codex
  not to point it at a database that holds real store data.
- Treat Codex's output as unverified: read `git diff`, re-run the tests, and judge each review
  finding on its merits before reporting it or acting on it. Say clearly which parts Codex did.
