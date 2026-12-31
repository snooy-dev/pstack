# External harnesses

Each `cli:<harness>:<model> [effort]` entry fills one worker or judge seat. Use the [worker runner](../scripts/run-external.py) with Python 3.9+ and the chosen CLI's own sign-in. Native seats keep using the host subagent tool.

## Before dispatch

- Split the first two colons only. Pass `agy`, `codex` or `claude` as `--cli` and the exact remaining model ID as `--model`. Reject unknown CLIs, extra arguments and IDs starting with a dash. Pass configured effort separately (`low`, `medium`, `high`, `xhigh`). Apply role adjustments only at supported levels. Keep panel efforts fixed. Judge independence follows the model developer, e.g. Claude on agy is Anthropic. Skip judges with unknown vendors.
- Give the worker the task, ownership, constraints, required checks and expected report. Use the absolute `worker.md` kickoff and `poteto-mode/SKILL.md` path only for workspace assignments that need those instructions.
- For approval, include the quoted brief or an inspectable input file. Name the receiving service and gateway, CLI, model, effort, inputs, all accessible roots and commands. Explain which dependencies the worker must discover. Include automatic prompt additions such as absolute workspace and skill paths. Omit credentials and private transcripts. A list of suggested reads does not restrict access.

### Choose the scope

For local `agy`, choose the smallest scope that lets the worker finish. Other CLIs support workspace assignments here. If a requested restriction cannot be enforced, stop that seat.

| Task | Runner options | What the worker receives |
| --- | --- | --- |
| Opinion on supplied text | `--text-only` | The brief in a fresh empty workspace with file reads denied. |
| Review a fixed set of files | `--project "$root" --file src/a.py --file specs/a.md` | A fresh read-only copy of the selected files, with relative names. |
| Trace a defect, dependencies or change impact | `--project "$worktree"` | Read files directly. For autonomous search with approved sandboxed commands, add `--read-only-shell`. Otherwise use `--file-index` for discovery without a shell. |
| Implement and test | `--project "$worktree" --write` | An authorized writable worktree. Declare the checks below. |

Use a self-contained brief for text and file reviews. Do not include the worker kickoff, source paths, private logs or unapproved attachments. Inspect the file contents and names before sending. The runner omits the original workspace and skill paths. The CLI still runs under its own account and can see its temporary working directory. If the task forbids all host context, verify that separately.

In an approved worktree, let the worker follow references as needed. The optional index includes tracked files and non-ignored untracked files. An omitted path can still exist and be readable. Include ignored files when assessing what the project exposes. For a missing input outside scope, have the worker report the path and reason. Resolve the new scope before sending more. Start a fresh limited review with the approved inputs. Never reframe a narrow request as repository-wide to get approval.

### Search with a sandboxed shell

Use [local agy shell discovery](../../../docs/harness/antigravity.md#sandboxed-shell-discovery) only after confirming terminal sandbox enforcement on this host and approval for its visibility. This grants sandboxed command execution, not a command allowlist. The runner starts in empty scratch space. The project and instructions are read-only references. Ask the reviewer to search using absolute paths and report evidence. Do not authorize builds, project scripts or unsandboxed commands for this role.

If the task needs status or diff and the operator approves Git metadata access, add `--read-git` for a checkout with its own `.git` directory. For linked worktrees, supply an approved diff instead. Start each shell review fresh. If private files must stay inaccessible, use selected inputs or a sanitized checkout. Report any denial or sandbox failure without widening permissions.

## Prepare a worker

Set `mode_dir` to the installed poteto-mode folder. Give parallel writers separate worktrees or disjoint outputs. Run `--check` with the assignment options before launch. It checks local paths and flags. For a required agy seat, check `agy models` early in the same execution environment. A sandbox can block the account store or network. Distinguish host approval, CLI access, model availability and a completed turn. Never change global trust or switch providers to clear a denial.

```bash
runner="$mode_dir/scripts/run-external.py"
args=(--cli "$harness" --model "$model" --project "$worktree" --json)
if [[ -n ${effort:-} ]]; then args+=(--effort "$effort"); fi
# Example for an authorized developer: args+=(--write --verify 'npm test')
python3 "$runner" "${args[@]}" --check
printf '%s' "$brief" | python3 "$runner" "${args[@]}"
```

- Use `--pstack-root` for a separate installed plugin containing `plugin.json`, especially when editing this checkout. Repeat `--skill NAME` for required siblings or use absolute skill folders for separate installs. Include required principles and indirect dependencies. Keep instruction paths read-only.
- Default to read-only for judges and investigations. For authorized development use `--write`. The worker edits the project, runs the checks, fixes failures and reports results. Repeat `--expect relative/path` for deliverables that must change. This checks outputs after execution. The whole worktree remains writable.
- For an authorized simple test command, use `--verify 'npm test'` with `--write`. Codex runs under its sandbox. For agy and Claude this also requests a session permission rule for that command, which can match prefixes on some platforms. Review the actual test and its scripts first. Never derive permissions from worker output. Put other checks in the brief under normal CLI permissions.
- Codex uses `read-only` or `workspace-write` without adding writable roots. On Windows it requests [MXC](https://learn.chatgpt.com/docs/windows/windows-sandbox) for this session where supported. Instruction files inside a writable tree remain writable under Codex. Claude reviewers have Read, Glob and Grep. Claude writers also have Edit, Write and Bash. For agy, follow the scope table above. File rules alone cannot contain shell commands. If the required boundary cannot be enforced, report that seat blocked.

## Run and collect

Launch each seat with the host's background command facility and keep its handle. Wait for each result before combining edits. On timeout or cancellation, check for a running worker and partial edits before retrying. Keep stderr separate. Associate the JSON `session_id`, CLI, scope, project and response with the seat. Both `model` and `requested_model` identify the request. For vendor-dependent judgments, confirm the actual model from that turn's provider metadata or report it unverified. Check the diff, artifacts and command results. A reply can report a denied action or failed test.

For a workspace follow-up needing that worker's context, use `--resume <session_id>` with the same route, project, access and skill options. Use only the ID returned by that seat. Update output and check expectations for this turn. Never resume the latest global session. Start fresh for independent reviews or unrelated work.

If execution is denied, a CLI fails or required evidence is missing, report the cause and partial changes. Address the cause before retrying. Use the calling panel's dropout rule or the next eligible judge. For a single blocked worker, ask for a new choice only when no authorized path remains.

## Usage terms

Keep credentials inside each official CLI. Never extract tokens, pool accounts, relay other users' requests or turn the CLI into a raw model proxy.

- [Google explicitly permits Antigravity as a subagent](https://antigravity.google/docs/faq/) through supported interfaces.
- [OpenAI documents Codex automation](https://developers.openai.com/codex/noninteractive) using the CLI's saved authentication.
- [Claude Code supports print mode](https://code.claude.com/docs/en/cli-reference). Users authenticate directly. [Anthropic's terms](https://code.claude.com/docs/en/legal-and-compliance) impose additional conditions on offering Claude Code in products and services.
