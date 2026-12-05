#!/usr/bin/env python3
"""Check that shipped skills and the published indexes agree."""

import argparse
import json
import os
import re
from collections import Counter
from pathlib import Path

import yaml
from yaml.nodes import MappingNode, ScalarNode

SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
SKILL_PATH = re.compile(rf"(?:\./)?({SLUG}/{SLUG})")
ROW = re.compile(r"^\s*\|\s*\**\[([^\]]+)\]\(([^)]+)\)\**\s*\|")


def compare(source, expected, entries, errors):
    counts = Counter(entries)
    for key in sorted(expected - counts.keys()):
        errors.append(f"{source}: missing {key}")
    for key in sorted(counts.keys() - expected):
        errors.append(f"{source}: unknown {key}")
    for key, count in sorted(counts.items()):
        if count > 1:
            errors.append(f"{source}: duplicate {key}")


def read_index(root, document, category, errors):
    entries = []
    for line in (root / document).read_text(encoding="utf-8").splitlines():
        match = ROW.match(line)
        if not match:
            continue
        label, target = match.groups()
        target = target.removeprefix("./").removesuffix("/").removesuffix("/SKILL.md")
        path = f"{category}/{target}" if category else target
        if not SKILL_PATH.fullmatch(path):
            errors.append(f"{document}: invalid skill link {match[2]}")
            continue
        if label != path.rsplit("/", 1)[-1]:
            errors.append(f"{document}: label {label!r} does not match {path}")
        entries.append(path)
    return entries


def skill_files(root):
    for directory, subdirs, files in os.walk(root):
        subdirs[:] = sorted(name for name in subdirs
                            if not name.startswith(".") and name not in {"node_modules", "__pycache__"})
        if "SKILL.md" in files:
            yield Path(directory) / "SKILL.md"


def validate(root):
    errors = []
    skills = set()
    for file in skill_files(root):
        path = file.parent.relative_to(root).as_posix()
        if not SKILL_PATH.fullmatch(path) or file.is_symlink():
            errors.append(f"{path}/SKILL.md: invalid skill path")
            continue
        skills.add(path)
        lines = file.read_text(encoding="utf-8").splitlines()
        if not lines or lines[0] != "---" or "---" not in lines[1:]:
            errors.append(f"{path}/SKILL.md: missing YAML frontmatter")
            continue
        try:
            frontmatter = yaml.compose("\n".join(lines[1:lines.index("---", 1)]),
                                       Loader=yaml.SafeLoader)
        except yaml.YAMLError as error:
            errors.append(f"{path}/SKILL.md: invalid YAML frontmatter: {error}")
            continue
        names = [value for key, value in frontmatter.value
                 if isinstance(key, ScalarNode) and key.value == "name"
                 ] if isinstance(frontmatter, MappingNode) else []
        name = names[0] if len(names) == 1 else None
        if (not isinstance(name, ScalarNode) or name.tag != "tag:yaml.org,2002:str"
                or name.value != file.parent.name):
            errors.append(f"{path}/SKILL.md: name must match {file.parent.name}")

    manifest_name = ".claude-plugin/plugin.json"
    manifest = json.loads((root / manifest_name).read_text(encoding="utf-8"))
    listed = manifest.get("skills") if isinstance(manifest, dict) else None
    entries = []
    if not isinstance(listed, list):
        errors.append(f"{manifest_name}: skills must be a list")
    else:
        for entry in listed:
            match = SKILL_PATH.fullmatch(entry) if isinstance(entry, str) else None
            if not match:
                errors.append(f"{manifest_name}: invalid skill path {entry!r}")
            else:
                entries.append(match[1])
        compare(manifest_name, skills, entries, errors)

    for document in ("README.md", "README.zh-CN.md"):
        compare(document, skills, read_index(root, document, None, errors), errors)
    for index in sorted(root.glob("*/README.md")):
        category = index.parent.name
        if not re.fullmatch(SLUG, category):
            continue
        document = index.relative_to(root).as_posix()
        expected = {path for path in skills if path.startswith(f"{category}/")}
        compare(document, expected, read_index(root, document, category, errors), errors)
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=Path("."))
    args = parser.parse_args()
    try:
        errors = validate(args.root)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    for problem in errors:
        print(problem)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
