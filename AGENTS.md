# How We Work
- Tasks live in `.backlog/` (Backlog.md CLI; `backlog <cmd> --help`). Cards are local state excluded from git; only `.backlog/config.yml` is tracked. Chat is not state—rebuild context from `backlog task list --plain`, `git branch --list 'task/*'`, and `git worktree list`.
- Only the main agent mutates Backlog state (`create`, `edit`, status changes), and only from the `main` checkout. Workers have read-only access to their card: `BACKLOG_CWD=<main-checkout> backlog task <id> --plain`.
- Branch `task/<n>-<slug>` maps 1:1 to `task-<n>` (`<slug>` is a short lowercase kebab-case summary), with one branch, one worktree, and one worker per task.
- On a `task/*` branch, you are a worker. Your delegated card and explicit review requests define your scope; planning, Backlog state, dependencies, and integration belong to the main agent.
- Humans wait on every check; agents do not feel the wait. Run a check only to answer an open question, and always pick the cheapest check that can answer it.

## Planning
- If product direction, technical direction, or a key shared contract is open, run the `grilling` skill first.
- Work directly on `main` by default. Create a task only when work can proceed in parallel or will outlive the current session.
- While tasks are in flight, route every new request before creating anything: if it alters an active task's deliverable or touches its owned area, update that card (goal, decisions, acceptance criteria) and re-prompt the existing worker so it re-reads the card. Create a new task only for work independent of all in-flight tasks or arriving after related tasks are Done.
- Every task card must specify: **Goal**, **Decisions (with why)**, **Out of scope**, **Acceptance criteria**, and the **Check** that `integrate` will execute.
- Run slow suites (E2E, real devices, benchmarks) only when explicitly named on the card with a run count. Leave visual or at-a-glance judgments to the human—when work lands, state clearly what to inspect.
- Split tasks only where parts can advance independently, never merely to make pieces smaller. Prefer demoable end-to-end vertical slices.
- Group related tasks under a parent epic when helpful:
  `backlog task create "<title>" [-p <epic-id>] --ac "<criterion>" --dep <task-ids>`
- Complete foundational work that defines shared contracts or unblocks parallel streams on `main` first.
- Dispatch at most 5 concurrent workers, and only for tasks whose dependencies are Done. Escalate product decisions and irreversible trade-offs to the human.

## Execution & Dispatch
- **Main agent**: Work on `main` by default with one logical commit per complete change and checks proportional to risk.
- **Worker**: Work strictly inside your assigned worktree on `task/<n>-<slug>`. Never touch `.backlog/`, other branches, or another active task's area without an explicit contract change—if a contract change is required, stop and escalate to the main agent.
- Implement the smallest solution that fully satisfies the card.
- **Ambiguity**: If a shared or external contract is ambiguous, stop and ask in your session—never commit a guess. If a local implementation detail is ambiguous, make the smallest reversible choice consistent with existing conventions and proceed.
- Before refactoring code whose rationale is unclear, inspect its history (`git log -L`). Previously rejected alternatives stay rejected unless new facts reopen them.
- Docs and comments describe the current system only. Change history ("used to", "now X instead") belongs in the commit's `Why`. Point to source code or `--help` instead of duplicating API lists, signatures, or flags.
- Do not re-run a check that already passed on an unchanged tree. Write check outputs outside the worktree. On a red check, reproduce with the minimal failing command; escalate failures outside your diff to the main agent.
- **Commits**: Workers may create checkpoint commits, but before handoff the worktree must be clean, the card's check green, and the branch structured as a single logical change ready to squash onto `main` (the tip commit message becomes the `main` commit message):
  - **Subject**: `<type>(<scope>): 中文祈使句`
  - **Body**: `What / Why` — record lasting decisions, rejected alternatives with reasons, and the commit hash of any reversed decision. Omit the body only when behavior, contracts, module boundaries, persisted/config formats, toolchains, and test strategies are all unchanged.
- **Fresh worktree**: Bootstrap dependencies required for checks using the project's lockfile and local caches (`npm ci` / `pnpm i` / equivalent).
- **Dispatch & Handoff**:
  - Create an isolated worktree from `main` at `../<repo>-task-<n>` on branch `task/<n>-<slug>` (`<repo>` is the current directory name).
  - Start each worker fresh with three inputs only: its `task-<n>` ID, the absolute path to its worktree, and the absolute path to the `main` checkout. Everything else belongs on the card; route worker questions back to the main agent to record on the card.
  - Adapt dispatch to the active harness: use native multi-session, pane, or sub-agent orchestration (e.g., terminal pane managers, multi-thread GUIs, or CLI agent runners) when available to launch the worker in its worktree while keeping the main control session focused. If the harness cannot spawn workers directly, create the worktree and output the exact launch command and handoff payload for the user or external runner.
  - Keep the worker session alive until `integrate` succeeds so failed checks route straight back to the same worker; clean up the session upon successful integration.

## Review
- Separate code review requires an explicit user request (e.g., `review-changes`). Standard implementation verification and acceptance checks always apply.

## Integration
- `integrate` runs the card's check on the merged tree. Infer the narrowest existing command(s) covering the changed scope from repo configs (`package.json`, `Makefile`, `justfile`, CI, `pyproject.toml`, `Cargo.toml`, `go.mod`), or `check`/`ci` when crossing modules. Never invent commands or ask the human to configure them first.
- Invoke `.workflow/bin/integrate <n> -- <command> [args...]`, separating multiple commands with `--next-check` (e.g., `-- npm test --next-check npm run build`). Commands execute directly without a shell—never join them with `&&`/`;` or quote an entire command into one argument. Prefix non-executable scripts with `python`. If the repo has no check command, run `.workflow/bin/integrate <n>` and note it.
- `integrate` aborts and leaves `main` untouched on any safety violation: dirty `main`, uncommitted worker changes, edits to `.backlog/config.yml`, unmet dependencies, merge conflicts, state/worktree mismatches, or failed checks.
- On success, `integrate` squash-merges onto `main`, marks `task-<n>` Done, moves its card to `.backlog/completed/`, and removes the worktree and branch.
- Resolve `integrate` errors directly—never bypass its guardrails.
- Update this file with new conventions only when explicitly adopted by the human.
