"""Summarize local documentation signals without copying source excerpts."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit


EXCLUDED = {".git", ".scratch", "node_modules", "vendor", "dist", "build", "coverage",
            ".next", ".turbo", "target", "out", ".venv"}
ARCHIVES = {"archive", "archives", "old", "deprecated", "completed"}
SUFFIXES = {".md", ".mdx", ".rst", ".adoc", ".txt", ".mdc"}
RULE_NAMES = {".cursorrules", ".windsurfrules", ".clinerules"}
PATTERNS = {
    "plan-era": r"\b(phase\s+[0-9ivxlcdm]+|milestone|(implementation|migration|rollout|launch) plan|checkpoint|pause-and-resume|resume point|handoff)\b",
    "forward-looking": r"\b(will be added|will add|we will|planned|future work|roadmap|backlog|todo|next steps|remaining work|follow[- ]up)\b",
    "agent-instructions": r"\b(agent|cursor|claude|chatgpt|codex|prompt|handoff|resume|continue from here)\b",
    "owner-status": r"^#{1,6}\s*(owners?|status|assigned|assignee|next steps|remaining work)\b|\b(owner|status|assigned to|assignee):",
    "history": r"\b(completed|done|shipped|implemented|was added|we added|previously|history|completion)\b",
}
CONTRACT = re.compile(rb"\b(contract|api|schema|payload|event|command|endpoint)\b", re.I)
CONTRACT_JOURNEY = re.compile(
    rb"\b(phase|implementation plan|will be added|future work|roadmap|owner|status|checkpoint|handoff)\b", re.I
)


GIT_LOCATION_VARS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
                     "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_PREFIX")


def git_env():
    return {key: value for key, value in os.environ.items() if key not in GIT_LOCATION_VARS}


def git(repo, *args, codes=(0,)):
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=False,
                            env=git_env())
    if result.returncode not in codes:
        raise ValueError(f"git {args[0]} failed")
    return result.stdout


def tracker(repo):
    urls = git(repo, "config", "--null", "--get-regexp", r"^remote\..*\.url$", codes=(0, 1))
    hosts = set()
    for entry in os.fsdecode(urls).split("\0"):
        if "\n" not in entry:
            continue
        url = entry.split("\n", 1)[1]
        if "://" in url:
            try:
                hosts.add((urlsplit(url).hostname or "").lower())
            except ValueError:
                continue
        else:
            match = re.fullmatch(r"(?:[^@/:]+@)?([^/:]+):.+", url)
            if match:
                hosts.add(match[1].lower())
    return [name for host, name in (("github.com", "GitHub"), ("gitlab.com", "GitLab")) if host in hosts]


def inventory(repo, limit):
    patterns = {name: re.compile(pattern.encode(), re.I) for name, pattern in PATTERNS.items()}
    matches = {name: [] for name in (*patterns, "contract-journey")}
    docs, skipped, archives = [], [], set()
    paths = git(repo, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    for raw in sorted(set(paths.split(b"\0")) - {b""}):
        name = os.fsdecode(raw)
        path = Path(name)
        if (EXCLUDED.intersection(part.lower() for part in path.parts[:-1])
                or (path.suffix.lower() not in SUFFIXES and path.name.lower() not in RULE_NAMES)):
            continue
        full = repo / path
        if any((repo / component).is_symlink() for component in (path, *path.parents)):
            skipped.append({"path": name, "reason": "symlink"})
            continue
        if not full.is_file():
            skipped.append({"path": name, "reason": "not a worktree file"})
            continue
        try:
            with full.open("rb") as stream:
                docs.append({"path": name, "bytes": os.fstat(stream.fileno()).st_size})
                archives.update(str(p) for p in path.parents if p.name.lower() in ARCHIVES)
                contract = False
                journey = []
                for number, line in enumerate(stream, 1):
                    contract = contract or bool(CONTRACT.search(line))
                    if len(journey) < limit and CONTRACT_JOURNEY.search(line):
                        journey.append({"path": name, "line": number})
                    for category, pattern in patterns.items():
                        if len(matches[category]) < limit and pattern.search(line):
                            matches[category].append({"path": name, "line": number})
                room = limit - len(matches["contract-journey"])
                if contract and room:
                    matches["contract-journey"].extend(journey[:room])
        except OSError:
            skipped.append({"path": name, "reason": "read failed"})
    return {"trackers": tracker(repo), "documents": docs, "skipped": skipped,
            "archive_folders": sorted(archives), "signals": matches, "per_signal_limit": limit}


def markdown(report):
    print("# Stale Docs Audit\n")
    print("Tracker options:", ", ".join(report["trackers"]) or "not inferred")
    print("Worktree documents:", len(report["documents"]))
    print("Skipped candidates:", len(report["skipped"]))
    print("\nSignals are review leads only. Never use them as automatic disposition.\n")
    for group, entries in (("archive-folders", report["archive_folders"]), *report["signals"].items()):
        print(f"## {group}\n")
        if entries:
            print("```text")
            for item in entries:
                if isinstance(item, str):
                    print(json.dumps(item))
                else:
                    print(f"{json.dumps(item['path'])}:{item['line']}")
            print("```\n")
        else:
            print("_no matches_\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", default=".")
    parser.add_argument("--json", action="store_true", help="include an exact file inventory")
    args = parser.parse_args()
    try:
        limit = int(os.environ.get("MAX_HITS", "80"))
        if limit < 1:
            raise ValueError("MAX_HITS must be a positive integer")
        top = git(args.repo, "rev-parse", "--show-toplevel")
        repo = Path(os.fsdecode(top.removesuffix(b"\n")))
        report = inventory(repo, limit)
    except (OSError, ValueError) as error:
        parser.exit(1, f"audit_stale_docs: {error}\n")
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        markdown(report)


if __name__ == "__main__":
    main()
