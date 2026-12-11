"""Offline check of the Git index. Never import, execute or fetch Grove code."""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLATFORMS = {"chatgpt", "codex", "claude-code", "grok"}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf-8")


def require(valid, message):
    if not valid:
        raise ValueError(message)


def check():
    manifest = json.loads(git("show", ":grove.lock.json"))
    require(manifest["source"] == "foxn2000/grove-deep-research" and
            manifest["branch"] == "main" and re.fullmatch("[0-9a-f]{40}", manifest["commit"]),
            "Unexpected upstream or revision")
    expected = manifest["entries"]
    require(set(expected) == PLATFORMS | {"LICENSE"}, "Unexpected scope")
    # write-tree only records the index as a Git object. It does not change HEAD or files.
    tree = git("write-tree").strip()
    actual = {}
    for line in git("ls-tree", tree + ":grove").splitlines():
        info, name = line.split("\t")
        mode, kind, sha = info.split()
        require(mode == ("100644" if name == "LICENSE" else "040000"), name)
        actual[name] = {"mode": mode, "sha": sha}
    require(actual == expected, "Grove content or file modes differ from lock")
    files = {}
    for line in git("ls-tree", "-r", tree + ":grove").splitlines():
        info, name = line.split("\t")
        mode, kind, sha = info.split()
        require(kind == "blob", "Unexpected object in " + name)
        files[name] = mode
    for host in PLATFORMS:
        for skill in ("grove-search", "grove-insight"):
            folder = f"{host}/{skill}/"
            path = folder + "SKILL.md"
            require(files.get(path) == "100644", path)
            content = git("show", ":grove/" + path)
            require(f"name: {skill}" in content.split("---", 2)[1].splitlines(), path)
            if host in {"chatgpt", "grok"}:
                names = ["agent-brief"] if skill == "grove-search" else ["briefs", "report"]
                for ref in names:
                    require(files.get(folder + "references/" + ref + ".md") == "100644", ref)
            if host == "chatgpt":
                require("Pro モード" in content and "順に" in content, "Review GPT fallback: " + path)
    links = {p for p, m in files.items() if m == "120000"}
    require(links == {"codex/grove-insight/scripts", "codex/grove-insight/references"},
            "Review symlinks")
    for path in links:
        part = path.split("/")[-1]
        target = "claude-code/grove-insight/" + part
        require(git("show", ":grove/" + path) == "../../" + target, path)
        required = "grove.py" if part == "scripts" else "tree.md"
        require(target + "/" + required in files, "Missing " + required)
    require(not git("diff", "--name-only", "--", "grove", "grove.lock.json"),
            "Unstaged changes to Grove")
    print(f"OK  {len(files)} entries, 4 platforms, 8 skills, {len(links)} links  {manifest['commit']}")


if __name__ == "__main__":
    try:
        check()
    except (IndexError, KeyError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Check failed: {error}")
