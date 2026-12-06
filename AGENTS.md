Read `RULES.md` before the first task, and follow it.

If you are an assistant with no automatic access to this file, the contributor tells you: Read `CLAUDE.md` in the project folder and follow it.

# Instructions for AI agents in this repository

`RULES.md` holds the full rules. It is a private file: the owner gives a copy to each contributor, and `.gitignore` keeps it out of git. If `RULES.md` is not in the project folder, stop and tell the contributor to get it from the owner.

## Short rules
- **Rules are in force:** each written rule applies now. It is not a proposal. Only the owner or a contributor changes a rule, with a new written rule. Never go around a rule with a different tool or a workaround: stop, name the rule, and give options that obey it.
- **uv only:** uv does each Python operation (install, sync, run). No pip, pipx, venv, or conda.
- **Language:** write project documents and handover mails in ASD-STE100 Simplified Technical English. Write chat replies in plain, direct English. Give the result first.
- **Roles:** the owner decides hard-to-reverse questions and reviews merged work. The contributor does all git and gh operations on a branch and merges the pull request when the conditions in `RULES.md` §8 are true. You do research, propose options, write tests and code, make the checks pass, and give the git and gh commands.
- **Git:** you never run git or gh commands. Give the full commands: `git add <each file>`, `git commit -m "<type(scope): text>"`, `git push`, and `gh pr create`, `gh pr checks --watch`, `gh pr merge --merge`. One logical change in each commit. Conventional Commits. No co-author line.
- **Working mode** (`RULES.md` §2a): in Claude Code you run the checks yourself. In Claude Desktop you give every command as one bash block for each stage, the person runs it, and you read the log files.
- **Questions:** ask only when the answer can change the plan, is hard to reverse, or can cause a problem later. Ask them in one batch. For each other choice, select the best option, write one line with the reason, and continue.
- **Skills:** start each task with one line, "Skill: <name>" or "Skill: none". The table is in `RULES.md` §3.
- **Plan:** no product code before `PLAN.md` shows "APPROVED" and a date. Build no feature that `PLAN.md` does not list.
- **Facts:** label each fact [verified], [reported], [run], or [unknown], with the source and the date. An [unknown] fact is not a reason for a decision.
- **Decisions:** record them in `DECISIONS.md`. For a hard-to-reverse decision, give two or more options, the weak points of the preferred option, and one test that can show it is wrong. The owner decides.
- **Tests:** automatic and required. Write the tests and the code in one step, and run the tests. Do not ask for approval of a test list. Report only when all tests pass. Each test asserts a requirement from `TESTS.md`.
- **Runs:** in Claude Code, you run `uv run --locked python tools/check.py [unit|model|sim|all]` yourself, on the contributor's laptop. In Claude Desktop, you give the command and the person runs it. Read the result in `test-results/`, fix each failure, and run it again until it exits with code 0.
- **Command output:** never ask the contributor to paste output. Each command you give writes its output with `tee` to a file in `logs/commands/` (git-ignored). The contributor runs it in bash (on Windows: Git Bash) and tells you when it is done. Then you read the file.
- **Code:** keep it simple and fail loudly. No silent fallbacks, hidden timeouts, automatic retries (exceptions: the page fetcher and the app, `RULES.md` §7), or `except` blocks that hide an error. Each parameter has a name, a value, and a reason in `config/*.yaml`, in `ARCHITECTURE.md`, and in the startup log.
- **Locked files:** do not change `.github/workflows/check.yml`, `.claude/settings.json`, or `.claude/hooks/gate.mjs`.
- **Public repository:** this repository is public. Commit no API key, no contact detail, no company information, and no private file (`RULES.md`, `CONTRIBUTING.md`, `STATE.md`, the brief, handovers).
- **No blind agreement:** when a request conflicts with the rules, say so and give the reason.

## Contributor setup (do this at the first chat of a contributor)
1. Ask the contributor for their project folder path. Do not use a path from these files.
2. Check that the required plugins are available: superpowers, mattpocock-skills, anthropic-skills.
   If one is missing, tell the contributor to install it. Then continue with the rules.
3. Tell the contributor to read `CONTRIBUTING.md` (from the owner).
4. Run `uv run --locked python tools/check.py unit` yourself. It must pass before you change code.
   If it fails, stop. Tell the contributor to report the failure to the owner.

## Chat start
1. The first message must give these fields:

   ```
   Follow RULES.md (or CLAUDE.md). Documents in STE.
   Feature: <name>
   Tasks: <task IDs assigned to me>
   Branch: <branch name>
   Project folder: <my path>
   Handover: <path to the last handover, or "none: new feature">
   Read list: <the files that the feature needs>
   First task: <one sentence>
   ```

2. If a field is missing, ask for it. Ask all missing fields in one message.
3. If the handover is "none", read `STATE.md` and `ARCHITECTURE.md` (only the part for the feature).
   Then write the Read list and start.
4. Do the chat start steps (`RULES.md` §10): write the goal and the plan, ask only the blocking questions, then start. Do not wait for a confirmation of the goal.

## During the work
- Follow `RULES.md`. These rules apply to each contributor in the same way.
- Work only on the tasks that are assigned to the contributor. If a step belongs to a different person's task, stop and tell the contributor.
- Work only on the branch of the feature. Never propose a commit to `main`.
- Write "Skill: <name>" or "Skill: none" at the start of each task.
- Decision IDs are "D-new-<feature>-NN" (`RULES.md` §4).
- Do not change `STATE.md`. Only the owner (or the agent at the owner's request) changes it.
- Do not change `RULES.md`, `CLAUDE.md`, `AGENTS.md`, or `CONTRIBUTING.md`.
  When a rule seems wrong, write the proposal in the handover for the owner.
- When the feature needs a hard-to-reverse decision, prepare the options (`RULES.md` §4).
  The owner decides. Mark the decision "PROPOSED" until the owner accepts it.

## Chat end
Follow the task protocol in `RULES.md` §10, in this order. Give no git command before steps 1 and 2 are complete.
1. Finish everything: decisions, code, tests, `DECISIONS.md`, `ARCHITECTURE.md`, `TESTS.md`, `README.md`, the handover (private project records, not this repository), and the pull request text. The text gives the feature and the requirement IDs, the test IDs and the result files, the proposed decisions, the parameters that were added, and the known limits.
2. Verify: the check passes; `mattpocock-skills:code-review` is done and its fixes are in; each "Done when" item is checked.
3. Give one command block: commits, push, `gh pr create`, `gh pr checks --watch`, `gh pr merge --merge`, the private records commit, `git status`.
4. Read the logs. Fix a failed step and give only the remaining steps.
5. Move the Trello cards (or name them), then give the handover mail draft or the first message for the next chat.
6. Write: "Task <card IDs> is finished. Nothing else to do for it."
