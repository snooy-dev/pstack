# External harnesses

A role or panel entry of `cli:<harness>:<model> [effort]` delegates one complete task to a local CLI. Split only the first two colons. Use the exact CLI model ID (one token without commas) and an optional separate effort (`low`, `medium`, `high`, `xhigh`). Only the three commands below are valid. Reject unknown harnesses, extra arguments and IDs beginning with `-`. Never infer a route from a model family or pass a `cli:` value to a native subagent tool.

## Before dispatch

- Keep the selected CLI and model. Apply the calling skill's effort adjustment only at supported levels, capped at `xhigh`. Keep panel efforts fixed. When effort is unset, remove the entire `--effort` pair or the Codex `-c` pair. For family and cross-judge checks use the underlying model's developer, e.g. Claude on agy is Anthropic. Skip a judge whose vendor you cannot establish.
- Run in the assigned local worktree or workspace, with separate outputs for parallel writers. Respect the caller's permissions and data-sharing limits. Use a read-only sandbox for judges and other read-only roles. If the environment cannot enforce the required access, report the role blocked. Never bypass approvals or edit persistent permission settings.
- Give the CLI the same self-contained brief as the native worker, including accessible paths, scope, required checks, output location and report format. Preserve the worker.md kickoff and poteto-mode instructions for poteto-agent tasks. Explicitly tell it to do the work itself, without further delegation or external harness calls. A worker receiving that instruction must ignore delegation rules, including any loaded model settings.

## Prepare an agy assignment

Use the [bundled runner](../scripts/run-agy.py) for every `cli:agy:` entry. Set `mode_dir` to the installed poteto-mode folder and `worktree` to the absolute path of this worker’s assigned project or worktree. Use absolute paths in the kickoff. Do not rely on the caller’s current directory.

Use Python 3.9+ and an argument list (`agy_args=()` in Bash). For preflight, run the following command after assembling the options below. At setup time use the main harness's project and omit unknown task-specific options. At dispatch use the assigned worktree.

```bash
python3 "$mode_dir/scripts/run-agy.py" --project "$worktree" --model "$model" "${agy_args[@]}" --check
```

- When running a checkout's script against a different installed plugin, append `--pstack-root "$installed_root"` pointing to its directory containing `plugin.json`. The runner adds external instruction directories with `--add-dir`. Check the printed paths before granting trust.
- For an authorized live read test, use `--probe relative/file.txt` with the model, project and skill arguments, omitting `--write` and `--expect`. Choose a non-sensitive UTF-8 file. This consumes a model call. If blocked, check host access to CLI state, workspace trust prompts and existing permission rules before retrying.
- Identify the skills the brief and playbook require, including referenced principle skills. Append `--skill NAME` per sibling or `--skill /absolute/path/to/skill` for separate installations. Include transitive dependencies. Use only trusted skill folders. Never add the entire shared skills directory. If a required skill is missing, stop and report it.
- Default to read-only for judges, reviews and investigations. For explicitly authorized edits add `--write` and, for each required file deliverable, `--expect relative/path`. Keep outputs in the assigned worktree. Pass shared inputs in the brief or place authorized copies in that worktree.
- Append `--effort "$effort"` only when configured. Run the same arguments with `--check` before the first use in a workspace. This local check cannot establish authentication, sandbox availability or effective runtime permissions. If an enforced read-only sandbox is required, verify it independently before dispatch.

## Run and collect

Run each command from its assigned worktree. Use the user's installed, unmodified CLI and its own authentication. Pass arguments as data, never evaluate settings or prompts as shell code. These shell examples use variables already populated with the validated model, effort, brief and Codex sandbox (`read-only` or, for authorized edits, `workspace-write`).

```bash
printf '%s' "$brief" | python3 "$mode_dir/scripts/run-agy.py" --project "$worktree" --model "$model" "${agy_args[@]}"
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
