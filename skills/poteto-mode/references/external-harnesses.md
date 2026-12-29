# External harnesses

Each `cli:<harness>:<model> [effort]` entry fills one worker or judge seat. Use the [worker runner](../scripts/run-external.py) with Python 3.9+ and the chosen CLI's own sign-in. Native seats keep using the host subagent tool.

## Before dispatch

- Split the first two colons only. Pass `agy`, `codex` or `claude` as `--cli` and the exact remaining model ID as `--model`. Reject unknown CLIs, extra arguments and IDs starting with a dash. Pass configured effort separately (`low`, `medium`, `high`, `xhigh`). Apply role adjustments only at supported levels. Keep panel efforts fixed. Judge independence follows the model developer, e.g. Claude on agy is Anthropic. Skip judges with unknown vendors.
- Give the worker the same task, ownership, constraints, success criteria and required checks as a native worker. Include accessible inputs and the expected report. Keep the absolute `worker.md` kickoff and `poteto-mode/SKILL.md` path for poteto-agent assignments. A worker told to work directly ignores further routing instructions.
- For approval, include the actual quoted brief or an inspectable input file in the command. Identify the receiving service (including any configured gateway), CLI, model, effort, inputs, accessible paths and commands. Explain why the task needs that access. Omit credentials and private transcripts. Respect existing restrictions. Never bypass review or silently switch models.

## Prepare a worker

Set `mode_dir` to the installed poteto-mode folder. Use the assigned worktree as `--project`, with separate worktrees or disjoint outputs for parallel writers. Run `--check` with the assignment options before launch. It checks local paths and flags. Verify sign-in and required isolation separately. At setup, omit unknown task options.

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
- Codex uses `read-only` or `workspace-write` without adding writable roots. On Windows it requests [MXC](https://learn.chatgpt.com/docs/windows/windows-sandbox) for this session where supported. Instruction files inside a writable tree remain writable under Codex. Claude reviewers have Read, Glob and Grep. Claude writers also have Edit, Write and Bash. [agy](../../../docs/harness/antigravity.md#calling-agy-from-another-agent) reviewers use file tools, writers can run commands under CLI policy. File rules alone cannot contain shell commands. If the required boundary cannot be enforced, report that seat blocked.

## Run and collect

Launch each seat with the host's background command facility, keep its process handle and continue independent work. Wait for each handle before judging or combining edits. To cancel, stop that process through the host and inspect partial edits. Keep stderr separate. Parse stdout as JSON and associate `session_id`, CLI, model, project and response with that seat. Check the diff, artifacts and reported command results. A successful process alone cannot establish that the work passed.

For a follow-up needing that worker's context, send the new brief through the same runner with `--resume <session_id>` and the same route, project, access and skill options. Use only the ID returned by that seat. Update output and check expectations for this turn. Never resume the latest global session. Start fresh for independent reviews or unrelated work.

If execution is denied, a CLI fails or required evidence is missing, report the cause and partial changes. Address the cause before retrying. Use the calling panel's dropout rule or the next eligible judge. For a single blocked worker, ask for a new choice only when no authorized path remains.

## Usage terms

Keep credentials inside each official CLI. Never extract tokens, pool accounts, relay other users' requests or turn the CLI into a raw model proxy.

- [Google explicitly permits Antigravity as a subagent](https://antigravity.google/docs/faq/) through supported interfaces.
- [OpenAI documents Codex automation](https://developers.openai.com/codex/noninteractive) using the CLI's saved authentication.
- [Claude Code supports print mode](https://code.claude.com/docs/en/cli-reference). Users authenticate directly. [Anthropic's terms](https://code.claude.com/docs/en/legal-and-compliance) impose additional conditions on offering Claude Code in products and services.
