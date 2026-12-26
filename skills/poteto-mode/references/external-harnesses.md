# External harnesses

A role or panel entry of `cli:<harness>:<model> [effort]` delegates one complete task to a local CLI. Split only the first two colons. Use the exact CLI model ID (one token without commas) and an optional separate effort (`low`, `medium`, `high`, `xhigh`). Only the three commands below are valid. Reject unknown harnesses, extra arguments and IDs beginning with `-`. Never infer a route from a model family or pass a `cli:` value to a native subagent tool.

## Before dispatch

- Keep the selected CLI and model. Apply the calling skill's effort adjustment only at supported levels, capped at `xhigh`. Keep panel efforts fixed. When effort is unset, remove the entire `--effort` pair or the Codex `-c` pair. For family and cross-judge checks use the underlying model's developer, e.g. Claude on agy is Anthropic. Skip a judge whose vendor you cannot establish.
- Run in the assigned local worktree or workspace, with separate outputs for parallel writers. Respect the caller's permissions and data-sharing limits. Use a read-only sandbox for judges and other read-only roles. If the environment cannot enforce the required access, report the role blocked. Never bypass approvals or change permission settings.
- Give the CLI the same self-contained brief as the native worker, including accessible paths, scope, required checks, output location and report format. Preserve the worker.md kickoff and poteto-mode instructions for poteto-agent tasks. Explicitly tell it to do the work itself, without further delegation or external harness calls. A worker receiving that instruction must ignore delegation rules, including any loaded model settings.

## Run and collect

Use the user's installed, unmodified CLI and its own authentication. Pass arguments as data, never evaluate settings or prompts as shell code. These shell examples use variables already populated with the validated model, effort, brief and Codex sandbox (`read-only` or, for authorized edits, `workspace-write`).

```sh
agy --model "$model" --effort "$effort" -p "$brief"
printf '%s' "$brief" | codex exec --sandbox "$sandbox" --model "$model" -c "model_reasoning_effort=\"$effort\"" -
printf '%s' "$brief" | claude -p --model "$model" --effort "$effort"
```

Run only the selected command, once per assignment. Collect stdout as the worker's response, keep stderr separate, and verify the requested artifacts and checks. A zero exit alone is insufficient. [agy can deny a required action and exit successfully](https://antigravity.google/docs/cli/headless/).

On a missing CLI, invalid selection, authentication or permission failure, nonzero exit, empty response or missing required work, report the cause. Use the caller's dropout rule for a panel or swarm, or try the next eligible cross-judge. For a single assignment, stop and ask for a new choice. Never silently substitute a native model.

## Usage terms

Keep credentials inside each official CLI. Never extract tokens, pool accounts, relay other users' requests or turn the CLI into a raw model proxy.

- [Google explicitly permits Antigravity as a subagent](https://antigravity.google/docs/faq/) through supported interfaces.
- [OpenAI documents Codex automation](https://developers.openai.com/codex/noninteractive) using the CLI's saved authentication.
- [Claude Code supports print mode](https://code.claude.com/docs/en/cli-reference). Users authenticate directly. [Anthropic's terms](https://code.claude.com/docs/en/legal-and-compliance) impose additional conditions on offering Claude Code in products and services.
