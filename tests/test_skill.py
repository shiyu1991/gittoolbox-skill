"""Public smoke tests. All git writes are confined to fresh local fixtures."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "skills" / "gittoolbox" / "scripts" / "gittoolbox.py"


class SkillTest(unittest.TestCase):
    def setUp(self):
        parent = ROOT / "test-results"
        parent.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=parent)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / "中文 空格"
        self.repo.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
                        TMPDIR=tmp.name, TEMP=tmp.name, TMP=tmp.name)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")

    def git(self, *args, check=True):
        return subprocess.run(["git", *args], cwd=self.repo, env=self.env, check=check,
                              capture_output=True, encoding="utf-8").stdout.strip()

    def commit(self, value, title="update"):
        (self.repo / "file.txt").write_text(value, encoding="utf-8")
        self.git("add", "file.txt")
        self.git("commit", "-qm", title)
        return self.git("rev-parse", "HEAD")

    def snapshot(self, *args, error=False):
        result = subprocess.run([sys.executable, str(TOOL), "--repo", str(self.repo), *args],
                                cwd=self.root, env=self.env, capture_output=True, encoding="utf-8")
        if error:
            self.assertNotEqual(result.returncode, 0)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout) if "--json" in args else result.stdout.strip()

    def test_initial_and_detached(self):
        self.assertIsNone(self.snapshot("--json")["oid"])
        sha = self.commit("A")
        self.git("checkout", "-q", "--detach")
        data = self.snapshot("--json")
        self.assertEqual((data["head"], data["oid"]), ("(detached)", sha))
        self.assertIsNone(data["ahead"])

    def test_path_and_status(self):
        self.commit("A")
        self.git("mv", "file.txt", "文件.txt")
        (self.repo / "文件.txt").write_text("B", encoding="utf-8")
        (self.repo / "new.txt").touch()
        original = (self.repo / ".git" / "index").read_bytes()
        self.assertEqual(self.snapshot("--json")["changes"],
                         dict(staged=1, unstaged=1, untracked=1, conflicts=0))
        self.assertEqual(original, (self.repo / ".git" / "index").read_bytes())

    def test_divergence_and_worktree(self):
        base = self.commit("A")
        self.git("branch", "topic")
        other = self.root / "second"
        self.git("worktree", "add", "-q", str(other), "topic")
        self.git("remote", "add", "origin", str(self.root / "never-contact"))
        self.git("update-ref", "refs/remotes/origin/main", base)
        self.git("branch", "--set-upstream-to=origin/main", "main")
        self.commit("B")
        self.assertEqual(self.snapshot("--json")["ahead"], 1)
        self.git("-C", str(other), "commit", "-q", "--allow-empty", "-m", "topic")
        self.git("update-ref", "refs/remotes/origin/main", "topic")
        data = self.snapshot("--json", "--compare", "origin/main", "HEAD")
        self.assertEqual((data["ahead"], data["behind"]), (1, 1))
        self.assertEqual(data["comparison"]["mergeBases"], [base])
        self.assertEqual((data["comparison"]["left"], data["comparison"]["right"]), (1, 1))
        self.assertEqual(len(data["worktrees"]), 2)
        self.assertEqual(self.git("branch", "--show-current"), "main")
        self.git("branch", "origin/main", "main")
        self.assertIn("不唯一", self.snapshot("--compare", "origin/main", "HEAD", error=True))
        self.assertIn(base, self.snapshot("--compare", "refs/remotes/origin/main", "HEAD"))
        self.git("update-ref", "-d", "refs/remotes/origin/main")
        self.assertEqual(self.snapshot("--json")["state"], "上游不可用")

    def test_conflict(self):
        self.commit("A")
        self.git("checkout", "-qb", "task")
        self.commit("task")
        self.git("checkout", "-q", "main")
        self.commit("main")
        self.git("merge", "task", check=False)
        data = self.snapshot("--json")
        self.assertEqual(data["changes"]["conflicts"], 1)
        self.assertIn("合并", data["operations"])

    def test_html_is_data(self):
        subject = "</script><script>window.unsafe=1</script>"
        self.commit("A", subject)
        path = Path(self.snapshot("--html"))
        self.assertTrue(path.is_relative_to(self.root))
        html = path.read_text(encoding="utf-8")
        self.assertNotIn(subject, html)
        payload = html.split('id="data">', 1)[1].split('</script>', 1)[0]
        self.assertEqual(json.loads(payload)["branches"][0]["title"], subject)
        self.assertNotIn("test@example.invalid", html)

    def test_untrusted_revision(self):
        self.commit("A")
        self.snapshot("--compare", "HEAD", "HEAD~0;echo TEST", error=True)
        self.snapshot("--compare", "HEAD", "--help", error=True)
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1")


if __name__ == "__main__":
    unittest.main()
