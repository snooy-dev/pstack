"""Mock CLI tests by default. A separate opt-in test calls the installed Google CLI."""

import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import unittest


MODE = Path(__file__).resolve().parents[1] / "skills/poteto-mode"
SCRIPT = MODE / "scripts/run-agy.py"
FAKE = r'''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
if args == ["--help"]:
    print("--sandbox --model --effort --settings --print --output-format --add-dir")
    sys.exit()
path = Path(args[args.index("--settings") + 1])
assert os.name == "nt" or path.parent.stat().st_mode & 0o077 == 0
record = dict(args=args, cwd=os.getcwd(), settings=json.loads(path.read_text()), path=str(path))
Path(os.environ["RECORD"]).write_text(json.dumps(record))
if os.getenv("CREATE_ARTIFACT"):
    Path("out").write_text("artifact")
print(os.getenv("NOTICE", ""), file=sys.stderr)
print(os.getenv("RESULT", '{"status":"SUCCESS","response":"verified"}'))
sys.exit(int(os.getenv("CODE", "0")))
'''


class MockAgyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.project = self.home / "repo with spaces"
        self.project.mkdir()
        self.record = self.home / "record"
        self.config = self.home / ".gemini/antigravity-cli/settings.json"
        self.config.parent.mkdir(parents=True)
        self.fake = self.home / "agy"
        self.fake.write_text(FAKE)
        self.fake.chmod(0o700)
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), RECORD=str(self.record),
                        PATH=str(self.home) + os.pathsep + os.environ["PATH"])

    def invoke(self, *args, cwd=None, script=SCRIPT, **env):
        launch = [sys.executable]
        if os.name == "nt":
            # Windows cannot execute the fake CLI's shebang. Never fall through to a real agy.
            launch.extend(["-c", """
import runpy, shutil, subprocess, sys
from pathlib import Path
fake = str(Path.home() / "agy")
which, run = shutil.which, subprocess.run
shutil.which = lambda name: fake if name == "agy" else which(name)
subprocess.run = lambda cmd, **kw: run(([sys.executable] if cmd[0] == fake else []) + cmd, **kw)
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name="__main__")
"""])
        return subprocess.run([*launch, script, *args], cwd=cwd or self.project,
                              env={**self.env, **env}, text=True, capture_output=True,
                              input="Read worker.md\n$(touch injected)")

    def record_run(self):
        data = json.loads(self.record.read_text())
        self.assertFalse(Path(data["path"]).exists())
        return data

    def test_read_only_worktree(self):
        def git(*args):
            subprocess.run(["git", *args], cwd=self.project, check=True, capture_output=True)
        git("init")
        git("-c", "user.name=Test", "-c", "user.email=test@example.org",
            "commit", "--allow-empty", "-m", "base")
        tree = self.home / "isolated"
        git("worktree", "add", "--detach", tree)
        (tree / "sub").mkdir()
        run = self.invoke("--model", "test-id", cwd=tree / "sub")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout.strip(), "verified")
        data = self.record_run()
        self.assertEqual(data["cwd"], str(tree))
        self.assertNotIn("--effort", data["args"])
        self.assertIn("--sandbox", data["args"])
        self.assertIn("$(touch injected)", data["args"][-1])
        self.assertFalse((tree / "injected").exists())
        perms = data["settings"]["permissions"]
        self.assertIn(f"read_file({tree})", perms["allow"])
        self.assertIn(f"read_file({MODE.parent})", perms["allow"])
        self.assertTrue({"command(*)", "mcp(*)", "write_file(*)"} <= set(perms["deny"]))

    def test_writer_preserves_settings_and_real_paths(self):
        link = self.home / "alias"
        link.symlink_to(self.project, target_is_directory=True)
        saved = '{"permissions":{"deny":["command(rm)"],"ask":["command(*)"],"allow":["command(ls)"]},"other":"private"}'
        self.config.write_text(saved)
        run = self.invoke("--project", link, "--model", "m", "--write", "--effort", "high")
        self.assertEqual(run.returncode, 0, run.stderr)
        data = self.record_run()
        self.assertEqual(data["cwd"], str(self.project))
        self.assertEqual(self.config.read_text(), saved)
        self.assertNotIn("other", data["settings"])
        self.assertEqual(data["args"][data["args"].index("--effort")+1], "high")
        perms = data["settings"]["permissions"]
        for key, values in json.loads(saved)["permissions"].items():
            self.assertTrue(set(values) <= set(perms[key]))
        self.assertIn(f"write_file({self.project})", perms["allow"])
        self.assertIn(f"read_file({self.project})", perms["allow"])
        self.assertIn(f"write_file({MODE.parent})", perms["deny"])

    def test_standalone(self):
        mode = self.home / ".agents/skills/poteto-mode"
        (mode / "scripts").mkdir(parents=True)
        for path in (SCRIPT, MODE / "worker.md", MODE / "SKILL.md"):
            shutil.copy(path, mode / path.relative_to(MODE))
        run = self.invoke("--model", "m", script=mode / "scripts/run-agy.py")
        self.assertEqual(run.returncode, 0, run.stderr)
        rules = self.record_run()["settings"]["permissions"]["allow"]
        self.assertEqual(rules, [f"read_file({self.project})", f"read_file({mode})"])

        # A linked sibling and a dependency in a separate installation.
        sibling = self.home / "cache" / "arena"
        separate = self.home / "other" / "swarm"
        for folder in (sibling, separate):
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text("test")
        (mode.parent / "arena").symlink_to(sibling, target_is_directory=True)
        run = self.invoke("--model", "m", "--skill", "arena", "--skill", separate,
                          script=mode / "scripts/run-agy.py")
        self.assertEqual(run.returncode, 0, run.stderr)
        data = self.record_run()
        rules = data["settings"]["permissions"]
        for folder in (sibling, separate):
            self.assertIn(str(folder), data["args"])
            self.assertIn(f"read_file({folder})", rules["allow"])
            self.assertIn(f"write_file({folder})", rules["deny"])
            self.assertIn(str(folder / "SKILL.md"), data["args"][-1])
        self.assertNotIn(f"read_file({mode.parent})", rules["allow"])

    def test_installed_plugin_probe(self):
        root = self.home / "installed plugin"
        (root / "skills/poteto-mode").mkdir(parents=True)
        (root / "skills/arena").mkdir()
        (root / "docs").mkdir()
        (root / "plugin.json").write_text('{"name":"pstack"}')
        (root / "skills/poteto-mode/SKILL.md").write_text("mode")
        files = [self.project / "input.txt", root / "skills/poteto-mode/worker.md",
                 root / "skills/arena/SKILL.md"]
        keys = [secrets.token_hex(12) for _ in files]
        for path, key in zip(files, keys):
            path.write_text(key)
        args = ["--pstack-root", root, "--skill", "arena", "--model", "m"]
        probe = [*args, "--probe", "input.txt"]
        self.assertNotEqual(self.invoke(*probe, "--write").returncode, 0)
        self.assertNotEqual(self.invoke(*args, "--probe", files[1]).returncode, 0)
        self.assertNotEqual(self.invoke(*probe).returncode, 0)
        reversed_result = json.dumps({"status":"SUCCESS","response":"\n".join(reversed(keys))})
        self.assertNotEqual(self.invoke(*probe, RESULT=reversed_result).returncode, 0)
        result = self.invoke(*probe, RESULT=json.dumps({"status":"SUCCESS","response":"\n".join(keys)}))
        self.assertEqual(result.returncode, 0, result.stderr)
        argv = self.record_run()["args"]
        self.assertEqual([argv[i+1] for i, a in enumerate(argv) if a == "--add-dir"],
                         [str(root / "skills"), str(root / "docs")])
        for path, key in zip(files, keys):
            self.assertIn(str(path), argv[-1])
            self.assertNotIn(key, argv[-1])
        self.assertNotIn(str(MODE), argv[-1])

        # An installed runner discovers its own plugin independently of the caller's cwd.
        runner = root / "skills/poteto-mode/scripts/run-agy.py"
        runner.parent.mkdir()
        shutil.copy(SCRIPT, runner)
        run = self.invoke("--model", "m", "--skill", "arena", script=runner,
                          GIT_CEILING_DIRECTORIES=str(self.home))
        self.assertEqual(run.returncode, 0, run.stderr)
        installed = self.record_run()
        self.assertEqual(Path(installed["cwd"]), self.project)
        self.assertIn(str(files[2]), installed["args"][-1])
        self.assertIn(str(root / "skills"), installed["args"])
        self.assertIn(str(root / "docs"), installed["args"])

    def test_missing_or_invalid_dependency(self):
        for name in ("missing-xyz", "../other", self.home / "repo with spaces"):
            run = self.invoke("--model", "m", "--skill", name)
            self.assertNotEqual(run.returncode, 0)
        self.assertFalse(self.record.exists())

    def test_preflight_and_invalid_input(self):
        self.assertEqual(self.invoke("--check").returncode, 0)
        self.assertNotEqual(self.invoke("--check", "--model=-bad").returncode, 0)
        (self.project / "existing-dir").mkdir()
        for args in (["--model=-bad"], ["--project", self.home],
                     ["--write", "--expect", "existing-dir"],
                     ["--write", "--expect", "../outside"]):
            self.assertNotEqual(self.invoke("--model", "m", *args).returncode, 0)
        for invalid in ('{', '{"permissions":{"ask":false}}', '{"toolPermission":"strict"}'):
            self.config.write_text(invalid)
            self.assertNotEqual(self.invoke("--model", "m").returncode, 0)
        self.assertFalse(self.record.exists())

    def test_failures_and_cleanup(self):
        for env in (dict(NOTICE="Tool permission denied"), dict(CODE="1"),
                    dict(RESULT="not JSON"), dict(RESULT='{"status":"SUCCESS","response":""}'),
                    dict(RESULT='{"status":"ERROR","response":"partial"}')):
            with self.subTest(env=env):
                run = self.invoke("--model", "m", **env)
                self.assertNotEqual(run.returncode, 0)
                self.assertFalse(run.stdout)
                self.record_run()

    def test_required_output(self):
        args = ["--model", "m", "--write", "--expect", "out"]
        self.assertNotEqual(self.invoke(*args).returncode, 0)
        (self.project / "out").write_text("artifact")
        self.assertNotEqual(self.invoke(*args).returncode, 0)
        (self.project / "out").unlink()
        self.assertEqual(self.invoke(*args, CREATE_ARTIFACT="1").returncode, 0)


@unittest.skipUnless(os.getenv("PSTACK_LIVE_AGY_MODEL"), "requires opt-in and signed-in agy")
class InstalledAgyTests(unittest.TestCase):
    def test_read_project_and_standalone_skills(self):
        # Generate the expected values outside the prompt. No project data is used.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            project.mkdir()
            mode = root / "skills/poteto-mode"
            (mode / "scripts").mkdir(parents=True)
            runner = mode / "scripts/run-agy.py"
            shutil.copy(SCRIPT, runner)
            extra = root / "skills/sample"
            extra.mkdir()
            (mode / "SKILL.md").write_text("Read worker.md.")
            keys = [secrets.token_hex(12) for _ in range(3)]
            files = (project / "input.txt", mode / "worker.md", extra / "SKILL.md")
            for path, key in zip(files, keys):
                path.write_text(key)
            command = [sys.executable, runner, "--project", project, "--skill", "sample",
                       "--model", os.environ["PSTACK_LIVE_AGY_MODEL"]]
            subprocess.run(command + ["--check"], check=True, cwd=project)
            run = subprocess.run(command, cwd=project, text=True, capture_output=True,
                                 input="Use file read tools only. Return the contents of input.txt, "
                                       "poteto-mode/worker.md and sample/SKILL.md in that order.")
            self.assertEqual(run.returncode, 0, run.stderr)
            for key in keys:
                self.assertIn(key, run.stdout)
