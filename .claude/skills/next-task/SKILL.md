---
name: next-task
description: Pick up and execute the next Ferret task file (tasks/S<stage>-<nn>.md) exactly as written, then record the result in PROGRESS.md.
argument-hint: "[optional task id, e.g. S2-03]"
disable-model-invocation: false
---

# /next-task

1. Read `PROGRESS.md`. The next task is the first row in the "Task log" whose Status is
   `todo` (or the id given as the argument). Never skip a task; tasks are ordered.
2. If the task id ends in `-00` it is a **gate task**: follow `human_in_loop.md` § "Gate
   procedure" exactly. With "Human actions: none" mark it done and continue with the next
   task in the same session; otherwise notify, list the actions and STOP (end the turn).
3. Otherwise open `tasks/<id>.md` and do, in order:
   a. Read every file listed under "Read first".
   b. Write the tests listed under "Test first". Run them and confirm they FAIL
      (red; any failure type counts). If they pass before you wrote the code, the test is wrong;
      fix the test — except when the task says the tests are characterisation tests that must
      pass first time (S0-02).
   c. Implement the "Steps" in order. Only touch the files under "Files touched".
   d. Run the "Acceptance" command(s). Compare with "Expected output".
   e. Run `uv run ruff check . && uv run ruff format --check . && uv run pytest -q -x tests/unit eval/tests`.
4. If acceptance passes: set the row to `done` in PROGRESS.md, fill in the date and
   the one-line result, then commit:
   `git add -A && git commit` with the exact message from the task's "Done when" and the
   trailer from CLAUDE.md "Finishing a task"; then `git push`.
5. If acceptance fails after 3 honest fix attempts: set the row to `blocked`, write
   the failing output (last 20 lines) under "Blockers" in PROGRESS.md, add an
   entry under "Open decisions" in `human_in_loop.md`, and stop.
6. Never edit `eval/` after `eval/FROZEN` exists. Never change a test's expected
   value to make it pass unless the task file explicitly says to.
