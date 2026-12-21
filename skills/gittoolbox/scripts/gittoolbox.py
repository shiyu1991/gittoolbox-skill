#!/usr/bin/env python3
"""Read a local Git working tree and optionally render a self-contained report."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from datetime import datetime


class GitError(Exception):
    pass


class Repository:
    def __init__(self, path):
        self.cwd = Path(path).resolve()
        if not self.cwd.is_dir():
            raise GitError("仓库目录不存在。")
        self.env = dict(os.environ, LC_ALL="C", GIT_OPTIONAL_LOCKS="0",
                        GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
        # A parent process may have set these for a different project.
        for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
                    "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
                    "GIT_NAMESPACE", "GIT_PREFIX"):
            self.env.pop(key, None)
        self.cwd = Path(self.git("rev-parse", "--show-toplevel"))

    def git(self, *args, missing=False):
        result = subprocess.run(
            ["git", "--no-pager", "--no-optional-locks", "-c", "color.ui=false",
             "-c", "core.fsmonitor=false", *args],
            cwd=self.cwd, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            stdin=subprocess.DEVNULL, timeout=60,
        )
        if missing and result.returncode == 1:
            return ""
        if result.returncode:
            if args == ("rev-parse", "--show-toplevel"):
                raise GitError("无法读取 Git 工作树，请检查目录和访问权限。")
            raise GitError(f"git {args[0]} 未成功，请在本机核对 Git 版本和仓库状态。")
        return result.stdout.decode("utf-8", "replace").rstrip("\n")

    def status(self):
        fields = self.git("status", "--porcelain=v2", "--branch", "--ahead-behind", "-z",
                          "--untracked-files=normal").split("\0")
        head = {}
        counts = dict(staged=0, unstaged=0, untracked=0, conflicts=0)
        records = iter(fields)
        for row in records:
            if row.startswith("# "):
                key, _, val = row[2:].partition(" ")
                head[key] = val
            elif row.startswith("? "):
                counts["untracked"] += 1
            elif row.startswith("u "):
                counts["conflicts"] += 1
            elif row.startswith(("1 ", "2 ")):
                counts["staged"] += row[2] != "."
                counts["unstaged"] += row[3] != "."
                if row.startswith("2 "):
                    next(records, None)  # original path, including spaces or newlines
        oid = head["branch.oid"]
        name = head["branch.head"]
        ab = head.get("branch.ab", "").split()
        upstream = head.get("branch.upstream")
        state = ("未提交过" if oid == "(initial)" else
                 "游离 HEAD" if name == "(detached)" else
                 "未设置上游" if not upstream else
                 "上游不可用" if not ab else
                 "与跟踪记录一致" if ab == ["+0", "-0"] else "存在独有提交")
        git_dir = Path(self.git("rev-parse", "--absolute-git-dir"))
        operations = [label for label, files in (
            ("变基或应用补丁", ("rebase-merge", "rebase-apply")),
            ("合并", ("MERGE_HEAD",)), ("拣选", ("CHERRY_PICK_HEAD",)),
            ("还原", ("REVERT_HEAD",)), ("二分查找", ("BISECT_START",))
        ) if any((git_dir / f).exists() for f in files)]
        return dict(head=name, oid=None if oid == "(initial)" else oid,
                    upstream=upstream, state=state, changes=counts, operations=operations,
                    ahead=int(ab[0]) if ab else None, behind=-int(ab[1]) if ab else None)

    def branches(self):
        fmt = "%00".join("%(" + k + ")" for k in (
            "refname", "objectname", "committerdate:iso8601-strict", "subject",
            "upstream", "symref", "HEAD"))
        out = self.git("for-each-ref", "--sort=-committerdate", "--format=" + fmt,
                       "refs/heads", "refs/remotes")
        data = []
        for row in out.split("\n") if out else []:
            ref, sha, date, title, upstream, symbolic, current = row.split("\0")
            if symbolic:
                continue
            data.append(dict(ref=ref, name=ref.split("/", 2)[2],
                             local=ref.startswith("refs/heads/"), sha=sha,
                             title=title, date=date, upstream=upstream, current=current == "*"))
        return data

    def worktrees(self):
        out = self.git("worktree", "list", "--porcelain", "-z")
        data = []
        for record in out.strip("\0").split("\0\0"):
            fields = {}
            for line in record.split("\0"):
                key, _, value = line.partition(" ")
                fields[key] = value
            data.append(dict(path=fields["worktree"], ref=fields.get("branch", ""),
                             oid=fields.get("HEAD", ""), locked="locked" in fields,
                             prunable="prunable" in fields, bare="bare" in fields))
        return data

    def compare(self, base, target, branches, head):
        def resolve(name):
            if name == "HEAD" and head:
                return head
            options = [b for b in branches if name == b["ref"]]
            if not options:
                options = [b for b in branches if name == b["name"]]
            if len(options) > 1:
                raise GitError("分支名不唯一，请使用完整的 refs/heads/ 或 refs/remotes/ 引用。")
            if options:
                return options[0]["sha"]
            if re.fullmatch(r"[0-9a-fA-F]{40}|[0-9a-fA-F]{64}", name):
                if self.git("cat-file", "-t", name) == "commit":
                    return name.lower()
            raise GitError("找不到比较目标，请核对本地分支、跟踪记录或完整提交 ID。")

        a, b = resolve(base), resolve(target)
        left, right = self.git("rev-list", "--left-right", "--count", a + "..." + b).split()
        bases = self.git("merge-base", "--all", a, b, missing=True).split()
        if len(bases) == 1:
            changes = self.git("diff", "--no-ext-diff", "--no-textconv", "--shortstat",
                               bases[0], b, "--") or "无文件变化"
        else:
            changes = "多个合并基点，未自动选择" if bases else "本地未找到共同祖先"
        return dict(base=base, target=target, baseId=a, targetId=b, left=int(left),
                    right=int(right), mergeBases=bases, changes=changes.strip())

    def snapshot(self, pair=None):
        state = self.status()
        branches = self.branches()
        data = dict(project=self.cwd.name, root=str(self.cwd),
                    time=datetime.now().astimezone().isoformat(timespec="seconds"),
                    branches=branches, worktrees=self.worktrees(), **state,
                    shallow=self.git("rev-parse", "--is-shallow-repository") == "true")
        if pair:
            data["comparison"] = self.compare(*pair, branches, state["oid"])
        return data


def render(data):
    template = Path(__file__).resolve().parents[1] / "assets" / "branches.html"
    # JSON lives in a non-executable script element. Escape HTML delimiters
    # separately, since even a Git subject can contain a closing script tag.
    payload = json.dumps(data, ensure_ascii=True).replace("<", "\\u003c").replace(">", "\\u003e")
    doc = template.read_text(encoding="utf-8").replace("__SNAPSHOT__", payload, 1)
    with tempfile.NamedTemporaryFile("w", suffix=".html", prefix="gittoolbox-",
                                     encoding="utf-8", delete=False) as report:
        report.write(doc)
    return report.name


def summary(data):
    print(data["root"], "·", data["head"], "·", (data["oid"] or "—")[:12])
    print(data["state"], data["upstream"] or "")
    if data["ahead"] is not None:
        print(f"本地独有 {data['ahead']} · 上游独有 {data['behind']}（本地跟踪记录）")
    print("暂存 {staged} · 未暂存 {unstaged} · 未跟踪项 {untracked} · 冲突 {conflicts}".format(**data["changes"]))
    for op in data["operations"]:
        print("正在进行", op)
    if data["shallow"]:
        print("浅克隆，比较只涵盖本地历史。")
    if "comparison" in data:
        c = data["comparison"]
        print(f"{c['base']} 独有 {c['left']} · {c['target']} 独有 {c['right']}")
        print("合并基点", ", ".join(c["mergeBases"]) or "—")
        print(c["changes"])
    print(f"工作树 {len(data['worktrees'])} · 分支 {len(data['branches'])}（最多列出最近 12 条）")
    for b in data["branches"][:12]:
        title = "".join(c for c in b["title"] if c.isprintable())
        print("*" if b["current"] else " ", b["ref"], b["sha"][:10], title)


def main():
    parser = argparse.ArgumentParser(description="GitToolBox 本地只读分支报告")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--compare", nargs=2, metavar=("BASE", "TARGET"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true")
    mode.add_argument("--html", action="store_true")
    args = parser.parse_args()
    try:
        data = Repository(args.repo).snapshot(args.compare)
        if args.html:
            print(render(data))
        elif args.json:
            print(json.dumps(data, ensure_ascii=False))
        else:
            summary(data)
    except (GitError, OSError, subprocess.TimeoutExpired) as exc:
        print(str(exc) if isinstance(exc, GitError) else "请检查 Git 是否可用、目录权限及读取耗时。",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    if sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
