# pstack in Antigravity

pstack skills use Cursor names. This reference covers Google Antigravity across Antigravity CLI (`agy`), Antigravity App, and Antigravity IDE. Read this file once per session, then map each Cursor name in a skill with the tables below. `<pstack>` means the folder that holds `skills/` and `docs/`. If a Cursor field has no row, drop it and say so. Never pass a field or value the tool schema rejects.

Install pstack as a plugin or as standalone skills:

- Plugin install. Run `agy plugin install https://github.com/snooy-dev/pstack`, or place the repo in `.agents/plugins/` for a workspace or `~/.gemini/config/plugins/` for a global install. Antigravity loads the root `plugin.json` directly. It registers the bundled skills and the `comment-sicko` agent. Spawn `poteto-agent` as Subagent fields below says. Type plugin skills as `/pstack:<name>`.
- Standalone skill install. Run `npx skills add snooy-dev/pstack` to install skills into `.agents/skills/` or `~/.gemini/config/skills/`. Type standalone skills as `/<name>`. Antigravity has a built-in `/swarm` command. Plugin installs avoid that collision with `/pstack:swarm`. On a standalone install, read `<pstack>/skills/swarm/SKILL.md` directly if the built-in `/swarm` takes precedence.

## Calling agy from another agent

For an external `cli:agy:` role, run [run-external.py](../../skills/poteto-mode/scripts/run-external.py) with `--cli agy`, Python 3.9+, and a signed-in Antigravity CLI. This runner is separate from Antigravity's native subagent tool. [run-agy.py](../../skills/poteto-mode/scripts/run-agy.py) remains a compatibility wrapper for `--cli agy`. See [External harnesses](../../skills/poteto-mode/references/external-harnesses.md) for the shared worker interface across `agy`, `codex`, and `claude`, including `--write`, `--verify`, `--expect`, `--json`, and `--resume`.

```bash
runner="$PSTACK_ROOT/skills/poteto-mode/scripts/run-external.py"
python3 "$runner" --cli agy --project "$WORKTREE" --skill arena --model "$MODEL" --check
printf '%s' "$BRIEF" | python3 "$runner" --cli agy --project "$WORKTREE" --skill arena --model "$MODEL" --json
printf '%s' "$FOLLOW_UP" | python3 "$runner" --cli agy --project "$WORKTREE" --skill arena --model "$MODEL" --resume "$SESSION_ID" --json
```

Choose the [scope](../../skills/poteto-mode/references/external-harnesses.md#choose-the-scope) before launch. Default workspace reviews deny edits and commands and use `--add-dir` for external instructions. Sessions with shell access use `read_file` for external instructions because the terminal can write to added workspace folders. With `--write`, the session sets `agentMode` to `accept-edits`, sets `toolPermission` to `request-review`, and allows edits inside `--project`. Instructions inside that worktree can be writable from the shell. Each `--verify` check adds a command permission rule that may prefix-match on some platforms.

Session rules deny MCP tools, URL tools, instruction edits through file tools, `.env`, `~/.ssh`, `~/.aws`, and `~/.gnupg`. By default, the runner also denies `.git` reads. A declared `git` check through `--verify` or explicit `--read-git` permits Git metadata reads. The temporary session file keeps existing `ask` and `deny` rules, builds its own `allow` list, and leaves global settings and trust unchanged. Check for other sensitive inputs before sharing a worktree.

The runner requests [terminal sandboxing](https://antigravity.google/docs/cli/sandbox/). Some hosts ignore this flag. Session rules cannot override an outer sandbox or guarantee OS-level isolation. Check the host sandbox separately for sensitive tasks. Antigravity CLI [permissions](https://antigravity.google/docs/permissions/) are separate from App workspace trust. For a blocked action, inspect stderr, the resolved paths, and existing CLI rules. Avoid global wildcards and permission bypass flags.

### Read-only assignments

Use the local CLI for these examples. A remote project has separate permissions and settings.

```bash
args=(--cli agy --model "$MODEL" --json)
printf '%s' "$SUMMARY" | python3 "$runner" "${args[@]}" --text-only
printf '%s' "$BRIEF" | python3 "$runner" "${args[@]}" --project "$WORKTREE" --file README.md --file plugin.json
printf '%s' "$BRIEF" | python3 "$runner" "${args[@]}" --project "$WORKTREE" --file-index
```

Text and selected files start a fresh session and require agy support for `--disable-slash-commands` to suppress skill expansion. They cannot use workspace skills, probes, writes or `--resume`.

For a project-wide review, `--file-index` supplies relative paths for tracked files and new files that Git does not ignore. Review the candidate names with `git ls-files --cached --others --exclude-standard -- .` in the project directory. The runner omits missing files, links and paths with a `.git` or `.env*` component. No index is added by default.

Use `--timeout SECONDS` to change the agy turn limit from 900 seconds. Check the specific session's `model` and tool results in its [transcript](#paths) when the verdict depends on who ran the task. Do not forward the transcript.

### Sandboxed shell discovery

For directory listing, file search and dependency tracing, run a fresh local review from a verified sandbox host.

```bash
review=(--cli agy --model "$MODEL" --project "$WORKTREE" --read-only-shell --json)
python3 "$runner" "${review[@]}" --check
printf '%s' "$BRIEF" | python3 "$runner" "${review[@]}"
```

The runner launches agy in a disposable directory. It supplies absolute project and instruction paths through `read_file` without adding workspace folders. It sets `toolPermission` to [`proceed-in-sandbox`](https://antigravity.google/docs/permissions/) with no command allow rules. Shell commands may write in scratch space. Outside-sandbox requests require review. Never approve them for discovery. Shell discovery cannot resume a session or combine with writes, probes, a file index or limited inputs.

Add `--read-git` only for approved Git metadata in an ordinary checkout. Use `git --no-optional-locks -C "$WORKTREE" status --short` or `git --no-optional-locks -C "$WORKTREE" diff --no-ext-diff --no-textconv`. Omitting this flag denies Git metadata reads through file tools. Do not rely on it to hide private files from shell commands.

`--check` reports paths and CLI options. Verify search and write denial on disposable fixtures before relying on a new host. Keep project and instruction roots outside writable temp and cache locations. On Windows, other folders outside the user profile may be readable. If that visibility is unacceptable or sandbox support is uncertain, leave shell access off. Use `--file-index` for an approved worktree or `--file` for selected inputs.

### Verification

To check an installed plugin from a separate checkout, run the checkout's `run-external.py` with `--pstack-root` set to the installed plugin directory that holds `plugin.json`. In PowerShell, set `$InstalledRoot` to that plugin directory and `$Model` to a signed-in CLI model ID:

```powershell
$runner = "skills/poteto-mode/scripts/run-external.py"
$options = @("--cli", "agy", "--project", "$PWD", "--pstack-root", $InstalledRoot, "--skill", "arena", "--model", $Model)
python $runner @options --check
python $runner @options --probe README.md
```

Run `--check` with the exact options you plan to dispatch, including `--write`, `--verify`, `--expect`, and `--resume`. It verifies CLI flags through `--help` without reading stdin or calling a model. The output lists the resolved CLI, model, effort, access mode, `--add-dir` roots, `trustedWorkspaces` matches, `--verify` checks, and `--expect` paths. When a `git` check is declared, it also notes read-only `.git` metadata. A missing exact `trustedWorkspaces` entry alone does not prove a denial. Include the actual brief and inputs in the [Codex approval request](../../skills/poteto-mode/references/external-harnesses.md#before-dispatch).

Use `--probe <file>` for a live read-only check on a fresh session, without `--write` or `--resume`. Choose a non-sensitive UTF-8 file inside `--project`. The probe consumes one model call and compares each returned line against the project file, installed `worker.md`, and each declared `SKILL.md`, in order. A formatting error can also cause a mismatch. This probe does not test write permissions or `--verify` commands.

## Tools

| Cursor | Antigravity |
| --- | --- |
| `Task` | `invoke_subagent` with `TypeName`, `Role`, `Prompt`, and optional `Model` and `Workspace`. Use `send_message` to message an active or idle subagent, `manage_subagents` to list or kill subagents, and `define_subagent` to create a transient subagent. |
| `AskQuestion` | `ask_question`. In headless `agy -p` mode it is absent, so ask in plain text or follow autonomous-run rules. |
| Open a todolist, or copy steps into the todolist tool | Use `update_steps` for lists of 3 to 12 imperative steps, and pair it with `update_focus` to show live status while multi-step tools or background subagents run. If the checklist has fewer than 3 or more than 12 items, keep the list in your reply and update it at each phase. |
| Run another pstack skill (`/name` or "the **name** skill") | `read_file` on `<pstack>/skills/<name>/SKILL.md` and follow it. When you ask the user to type a skill, write `/pstack:<name>` for a plugin install or `/<name>` for a standalone skill install. |
| `/loop` | `schedule` with `DurationSeconds` for a one-shot timer or `CronExpression` for a recurring cron, or the `/schedule` slash command. |
| `control-ui` | Built-in `browser` subagent (`/browser`) for web UI checks, screenshots, and console or network inspection. Use Playwright or CDP where needed. |
| `control-cli` | `run_command`. Use tmux or a PTY for interactive TUIs. |
| `create-skill` | Built-in `agy-customizations` skill (`/agy-customizations`), or follow the Agent Skills format at agentskills.io. |
| `Grep`, `Glob` | Built-in search tools when the session offers them, or `run_command` with `rg`. |

## Subagent fields

| Cursor | Antigravity |
| --- | --- |
| `subagent_type: generalPurpose` | `TypeName: "self"`. It inherits the parent's toolset and system prompt. |
| `poteto-agent` | Spawn `invoke_subagent` with `TypeName: "self"`. Start `Prompt` with `"Read <pstack>/skills/poteto-mode/worker.md before anything else."`, then `"Read <pstack>/skills/poteto-mode/SKILL.md in full, including its Principles section, before any work."` |
| `comment-sicko` | On a plugin install, `comment-sicko` loads as a bundled agent (`TypeName: "comment-sicko"`). Otherwise spawn `TypeName: "self"` with `<pstack>/skills/no-comments/references/comment-sicko.md` verbatim, then the scope. |
| `readonly: true` | `TypeName: "research"`. It runs in a read-only sandbox with no network access. When the task needs MCP tools or network access without file edits, use `TypeName: "self"`, tell it not to edit files, and check `git status` afterward. |
| `readonly: false` | `TypeName: "self"`. It keeps write tools, shell access, and MCP servers. |
| `environment: "cloud"` | `Workspace: "branch"` for an isolated clone, or `Workspace: "share"` for an isolated working copy that shares repository storage. Name the branch or commit the worker checks out. |
| `environment: "local"` | `Workspace: "inherit"` (default). |
| `cloud_base_branch: <b>` | Set `Workspace` to `"branch"` or `"share"`, and tell the subagent to check out `<b>` first. |
| `run_in_background: true` | Omit. `invoke_subagent` always runs in the background and notifies you when it finishes. Do not poll. |
| `resume` | Follow poteto-mode's fresh-subagent default. When the task must reuse an active or idle subagent, message its `conversationId` with `send_message` instead of calling `invoke_subagent`. |
| `file_attachments` | List the file paths in `Prompt`. |

## Models

`invoke_subagent` accepts only four `Model` tiers: `"inherit"`, `"flash_lite"`, `"flash"`, and `"pro"`. Never pass a Cursor slug or an `agy models` slug to `invoke_subagent`.

| Cursor | Antigravity |
| --- | --- |
| `auto` or `inherit-parent` | `Model: "inherit"`, or omit `Model`. |
| Frontier code, judgment, and prose (`claude-opus-*`, `claude-fable-*`, `gemini-4-neon-xhigh`) | `Model: "inherit"` when the parent runs a frontier model, or `Model: "pro"`. |
| Fast or lightweight sweeps, such as transcript slicing | `Model: "flash"` or `Model: "flash_lite"`. |
| The `pstack-models.mdc` rule, `~/.cursor/rules/pstack-models.mdc` | `~/.agents/pstack-models.md`. Read it at task start if it exists. Map each listed model to an Antigravity tier with the rows above. |

For review panels (`arena` and `interrogate`), `invoke_subagent` picks tiers rather than specific vendor slugs. Panel runs give independent perspectives, but they do not guarantee distinct model vendors or a cross-vendor judge. State that limitation and skip vendor-dependent cross-judging unless distinct models ran. Run `agy models` to list exact account model slugs. For external headless runs, pass `--model <slug>` and the optional `--effort <level>` to the runner above. An explicit `/swarm` session supports per-worker `model` pinning through the `swarm` tool. Call `swarm` only when the user invoked `/swarm` or a swarm is active.

Handle `cli:` entries per [External harnesses](../../skills/poteto-mode/references/external-harnesses.md). The model mappings and detection overrides here apply only to native entries.

## setup-pstack

`invoke_subagent` selects a tier (`inherit`, `flash_lite`, `flash`, or `pro`), not an `agy models` slug. Follow `setup-pstack` with these changes:

- Detect. The detected values for `invoke_subagent` are the four tiers (`inherit`, `flash_lite`, `flash`, `pro`), plus `inherit-parent` and `auto`. Never write Cursor slugs or `agy models` slugs into the settings file.
- Defaults. Leave roles as `inherit-parent` so subagents inherit the session model, or map roles to tiers when the user wants tier overrides. Never claim that `~/.agents/pstack-models.md` pins specific vendors on `invoke_subagent`.
- Write. Write `~/.agents/pstack-models.md` with no frontmatter, then the comment lines, the `# defaults: 3` line, the `# budget` line, and one line per role from step 5. Overwrite the whole file.

## Paths

| Cursor | Antigravity |
| --- | --- |
| `.cursor/skills/` | `.agents/skills/` at the workspace root and ancestor directories up to the repository root (`.agent/skills/` is legacy). |
| `~/.cursor/skills/` | `~/.gemini/config/skills/`, shared by Antigravity App and Antigravity CLI. Antigravity CLI also reads `~/.gemini/antigravity-cli/skills/` and `~/.gemini/skills/`. |
| `~/.cursor/plugins/`, `.cursor-plugin/plugin.json` | `~/.gemini/config/plugins/` for global installs or `.agents/plugins/` for workspace installs. Plugin manifests use `plugin.json` or `.antigravity-plugin/plugin.json`. |
| `.cursor/rules/*.mdc`, always-applied rules | Use `AGENTS.md` or `GEMINI.md` for always-on rules with no frontmatter, or `~/.gemini/AGENTS.md` and `~/.gemini/config/AGENTS.md` globally. Rule files also live in `.agents/rules/*.md` (workspace) and `~/.gemini/config/rules/*.md` (global) with YAML frontmatter (`trigger` set to `always_on`, `model_decision`, `glob`, or `manual`). Antigravity ignores `.mdc` files. |
| Custom subagents (`agents/*.md`) | `.agents/agents/<name>.md` for workspace agents, `~/.gemini/config/agents/<name>.md` for global agents, or `<plugin>/agents/<name>.md` for plugin agents. |
| `https://github.com/cursor/plugins/blob/main/pstack/<path>` | `<pstack>/<path>` when that file exists locally. Read the local copy and never fetch it. Give the user the URL when they need a link. |
| Transcripts in `~/.cursor/projects/<slug>/agent-transcripts/` | `<appDataDir>/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` (compact) and `transcript_full.jsonl` (full). `<appDataDir>` is `~/.gemini/antigravity-cli` for Antigravity CLI or `~/.gemini/antigravity` for Antigravity App and Antigravity IDE. Run `agy conversations list` to list saved conversations. Read only the active workspace's sessions. |

## Cursor-only features

Antigravity has no Cursor Automations, Bugbot, Cursor cloud agents, or built-in PR tool. When a step needs one, put one line in your reply, `Skipped in Antigravity: <step>. <reason>.`, then go on to the next step. Do not stop, ask, or retry. When a later step needs what the skipped step made, such as a URL or a key, leave a placeholder and name it in the line.

| Cursor | Antigravity |
| --- | --- |
| Cursor Automations: routines, `update_state` routine calls, `api2.cursor.sh/automations` webhooks, routine wakes, and `SendToUser` secret requests | Skip with the line. |
| Bugbot | Bugbot comments on a GitHub PR are ordinary review threads, so triage them with `gh`. Skip a step that starts, waits for, or configures Bugbot. |
| Cursor cloud agents | `environment: "cloud"` maps to `Workspace: "branch"` or `"share"`, as in Subagent fields. Skip a step that needs Cursor's cloud dashboard or machine. |
| A built-in PR tool | Use the forge command that the step gives, such as `gh pr create`. That is not a skip, so write no line. |
