#!/usr/bin/env python3
"""Run a pstack assignment with session-scoped Antigravity CLI permissions."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


MODE = Path(__file__).resolve().parents[1]
SETTINGS = Path.home() / ".gemini/antigravity-cli/settings.json"


def project_root(explicit):
    if explicit:
        return explicit.resolve(strict=True)
    if shutil.which("git"):
        git = subprocess.run(["git", "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True)
        if git.returncode == 0:
            return Path(git.stdout.rstrip("\n")).resolve(strict=True)
    return Path.cwd().resolve()


def check_dir(path):
    home = Path.home().resolve()
    if path == home or path in home.parents or path == path.parent:
        raise ValueError(f"Refusing broad access to {path}")
    if any(secret == path or secret in path.parents
           for secret in (home / ".ssh", home / ".aws", home / ".gnupg")):
        raise ValueError(f"Refusing credential directory {path}")
    if re.search(r"[()*?\[\]\x00-\x1f]", str(path)):
        raise ValueError(f"Unsafe permission rule path: {path!s}")
    if not path.is_dir() or not os.access(path, os.R_OK | os.X_OK):
        raise ValueError(f"Directory unavailable: {path}")


def instruction_dirs():
    # A standalone skill can live beside unrelated plugins. Never grant its parent.
    if not all((MODE / name).is_file() and os.access(MODE / name, os.R_OK)
               for name in ("worker.md", "SKILL.md")):
        raise ValueError(f"Incomplete poteto-mode installation: {MODE}")
    root = MODE.parent.parent
    manifest = root / "plugin.json"
    if (MODE.parent.name == "skills" and manifest.is_file()
            and json.loads(manifest.read_text()).get("name") == "pstack"):
        return [root / name for name in ("skills", "agents", "docs")
                if (root / name).is_dir() and not (root / name).is_symlink()]
    return [MODE]


def dependencies(entries):
    """Resolve selected siblings, including symlinked and split installations."""
    skills = {}
    for entry in entries:
        path = Path(entry)
        if not path.is_absolute():
            if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", entry):
                raise ValueError(f"Expected a skill name or absolute directory: {entry}")
            # Prefer the installation the caller used over the resolved plugin cache.
            sibling = Path(__file__).absolute().parents[2] / entry
            path = sibling if sibling.is_dir() else MODE.parent / entry
        target = path.resolve()
        check_dir(target)
        source = target / "SKILL.md"
        if (not source.is_file() or source.resolve().parent != target
                or not os.access(source, os.R_OK)):
            raise ValueError(f"Missing or inaccessible skill: {source}")
        skills[entry] = target
    return skills


def session_settings(project, write, skills):
    check_dir(project)
    if write and not os.access(project, os.W_OK):
        raise ValueError(f"Workspace is not writable: {project}")
    try:
        config = json.loads(SETTINGS.read_text(encoding="utf-8"))
    except FileNotFoundError:
        config = {}
    if not isinstance(config, dict) or not isinstance(config.get("permissions", {}), dict):
        raise ValueError(f"Invalid settings in {SETTINGS}")
    if config.get("toolPermission") == "strict":
        raise ValueError("Strict CLI permissions require interactive approval")
    if write and config.get("agentMode") == "plan":
        raise ValueError("Plan mode does not authorize edits")
    permissions = config.get("permissions", {})
    for key in ("allow", "ask", "deny"):
        rules = permissions.setdefault(key, [])
        if not isinstance(rules, list) or not all(isinstance(r, str) for r in rules):
            raise ValueError(f"Invalid permissions.{key} in {SETTINGS}")
    allow, deny = permissions["allow"], permissions["deny"]
    allow.append(f"{'write_file' if write else 'read_file'}({project})")
    for path in dict.fromkeys([*instruction_dirs(), *skills.values()]):
        check_dir(path)
        allow.append(f"read_file({path})")
        if write and (project == path or path in project.parents):
            raise ValueError(f"Workspace overlaps protected instructions: {path}")
        deny.append(f"write_file({path})")
    for folder in (".ssh", ".aws", ".gnupg"):
        deny.append(f"read_file({Path.home().resolve() / folder})")
    if not write:
        deny.extend(["write_file(*)", "command(*)", "mcp(*)"])
    # Keep ask/deny rules and suppress automatic approval outside the workspace.
    return {"permissions": permissions, "toolPermission": "request-review",
            "agentMode": "accept-edits" if write else ""}


def response(run):
    sys.stderr.write(run.stderr)
    if run.returncode:
        raise ValueError(f"agy exited with status {run.returncode}")
    if re.search(r"denied|blocked|not allowed|requires? (?:approval|permission)|"
                 r"permission[s]?.allow|cannot prompt|sandbox (?:is )?unavailable",
                 run.stderr, re.I):
        raise ValueError("agy reported a blocked action or unavailable sandbox")
    result = json.loads(run.stdout)
    if not isinstance(result, dict):
        raise ValueError("Invalid agy response")
    if result.get("status") != "SUCCESS" or result.get("error"):
        raise ValueError(result.get("error") or "Unsuccessful agy result")
    message = result.get("response")
    if not isinstance(message, str) or not message.strip():
        raise ValueError("Empty agy response")
    return message


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, help="assigned worktree (default: Git root or cwd)")
    parser.add_argument("--write", action="store_true", help="authorize workspace edits")
    parser.add_argument("--skill", action="append", default=[], help="required sibling name or absolute skill directory")
    parser.add_argument("--model")
    parser.add_argument("--effort", choices=("low", "medium", "high", "xhigh"))
    parser.add_argument("--check", action="store_true", help="local preflight without a model call")
    parser.add_argument("--expect", action="append", default=[], help="required output file under project")
    args = parser.parse_args()
    project = project_root(args.project)
    skills = dependencies(args.skill)
    settings = session_settings(project, args.write, skills)
    outputs = {}
    for name in args.expect:
        path = (project / name).resolve()
        if project not in path.parents or not args.write:
            parser.error("--expect requires --write and a path inside the project")
        outputs[path] = path.stat() if path.exists() else None
    agy = shutil.which("agy")
    if not agy:
        raise ValueError("agy not found on PATH")
    agy = str(Path(agy).absolute())
    if args.check:
        help_run = subprocess.run([agy, "--help"], cwd=project, text=True,
                                  capture_output=True, timeout=15, check=True)
        flags = ["--settings", "--sandbox", "--output-format", "--model", "--print"]
        if args.effort:
            flags.append("--effort")
        missing = [f for f in flags if f not in help_run.stdout + help_run.stderr]
        if missing:
            raise ValueError("Unsupported agy flags: " + ", ".join(missing))
        for name, directory in skills.items():
            print(f"{name}: {directory}")
        print(f"Local check only: agy={agy} project={project} instructions={MODE}")
        return

    if not args.model or re.search(r"^-|[\s,]", args.model):
        parser.error("Supply a valid --model ID")
    brief = sys.stdin.read()
    if not brief.strip() or brief.lstrip().startswith("-"):
        parser.error("Supply a nonempty task on stdin starting with text")
    brief += f"\nWorkspace: {project}\npoteto-mode instructions: {MODE}\n"
    for name, directory in skills.items():
        brief += f"Skill {name}: {directory / 'SKILL.md'}\n"
    with tempfile.TemporaryDirectory(prefix="pstack-agy-") as temp:
        path = Path(temp) / "session.json"
        path.write_text(json.dumps(settings), encoding="utf-8")
        command = [agy, "--sandbox", "--settings", str(path), "--output-format", "json",
                   "--model", args.model]
        if args.effort:
            command.extend(["--effort", args.effort])
        run = subprocess.run(command + ["-p", brief], cwd=project, text=True,
                             stdin=subprocess.DEVNULL, capture_output=True)
    message = response(run)
    for path, previous in outputs.items():
        if project not in path.resolve().parents or not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Missing or invalid output: {path}")
        if previous and path.stat().st_mtime_ns == previous.st_mtime_ns and path.stat().st_ino == previous.st_ino:
            raise ValueError(f"Expected output was not updated: {path}")
    print(message)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(f"pstack: {exc}")
