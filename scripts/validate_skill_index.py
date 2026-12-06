#!/usr/bin/env python3
"""Validate shipped skill format and catalog registration."""

import argparse
import json
import os
import re
import subprocess
from collections import Counter
from pathlib import Path

import yaml
from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode
from yaml.nodes import MappingNode, ScalarNode

SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
SKILL_PATH = re.compile(rf"{SLUG}/{SLUG}")
MANIFEST_PATH = re.compile(rf"\./({SLUG}/{SLUG})/?")
CATALOG_LINK = re.compile(rf"(?:\./)?({SLUG}(?:/{SLUG})?)(?:/SKILL\.md|/)?")
MARKDOWN = MarkdownIt("commonmark").enable("table")
STR = "tag:yaml.org,2002:str"
FIELD_NAMES = {"name", "description"}
INTERFACE_NAMES = {"display_name", "short_description", "default_prompt"}
CONTENTS = re.compile(r"^ {0,3}#{1,6} (?:Table of )?Contents(?: +#*)? *$", re.I)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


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
    content = (root / document).read_text(encoding="utf-8")
    tree = SyntaxTreeNode(MARKDOWN.parse(content))
    for row in tree.walk():
        if row.type != "tr" or not row.children or row.children[0].type != "td":
            continue
        links = [node for node in row.children[0].walk() if node.type == "link"]
        if len(links) != 1:
            continue
        link = links[0]
        label = "".join(node.content for node in link.walk() if node.type in {"text", "code_inline"})
        target = link.attrs["href"]
        match = CATALOG_LINK.fullmatch(target)
        skill = match[1] if match else ""
        path = f"{category}/{skill}" if category else skill
        if not match or not SKILL_PATH.fullmatch(path):
            errors.append(f"{document}: invalid skill link {target}")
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


def is_string(node):
    return isinstance(node, ScalarNode) and node.tag == STR


def fields(node):
    if not isinstance(node, MappingNode):
        return None
    result = {}
    for key, value in node.value:
        if not is_string(key) or key.value in result:
            return None
        result[key.value] = value
    return result


def read_yaml(text, document, errors):
    try:
        return yaml.compose(text, Loader=yaml.SafeLoader)
    except yaml.YAMLError as error:
        errors.append(f"{document}: invalid YAML: {error}")
        return None


def validate_frontmatter(frontmatter, document, slug, errors):
    # Check the name separately so a malformed/missing name gets a useful diagnostic.
    names = [value for key, value in frontmatter.value
             if is_string(key) and key.value == "name"] if isinstance(frontmatter, MappingNode) else []
    if len(names) != 1 or not is_string(names[0]) or names[0].value != slug:
        errors.append(f"{document}: name must match {slug}")
        return
    entries = fields(frontmatter)
    if entries is None or entries.keys() != FIELD_NAMES:
        errors.append(f"{document}: frontmatter must contain exactly name and description")
        return
    description = entries["description"]
    if not is_string(description) or not description.value.strip() or len(description.value) > 250:
        errors.append(f"{document}: description must be 1–250 characters")


def validate_ui(file, root, slug, errors):
    if not (file.exists() or file.is_symlink()):
        return
    document = file.relative_to(root).as_posix()
    if file.is_symlink() or file.parent.is_symlink() or not file.is_file():
        errors.append(f"{document}: must be a regular file under agents/")
        return
    top = fields(read_yaml(file.read_text(encoding="utf-8"), document, errors))
    interface = fields(top["interface"]) if top is not None and top.keys() == {"interface"} else None
    if interface is None or interface.keys() != INTERFACE_NAMES:
        errors.append(f"{document}: expected interface fields: {', '.join(sorted(INTERFACE_NAMES))}")
        return
    for key, value in sorted(interface.items()):
        if not is_string(value) or value.style not in {"'", '"'} or not value.value.strip():
            errors.append(f"{document}: {key} must be a nonempty quoted string")
    short = interface["short_description"]
    if is_string(short) and not 25 <= len(short.value) <= 64:
        errors.append(f"{document}: short_description must be 25–64 characters")
    prompt = interface["default_prompt"]
    if is_string(prompt) and not re.search(rf"(?<![\w$-])\${re.escape(slug)}(?![\w-])", prompt.value):
        errors.append(f"{document}: default_prompt must mention ${slug}")


def starts_with_contents(lines):
    # An early heading and list, not a literal example inside a fenced block.
    fence = ""
    for index, line in enumerate(lines[:20]):
        match = FENCE.match(line)
        if match:
            marks, tail = match.groups()
            if not fence:
                fence = marks
            elif marks.startswith(fence) and not tail.strip():
                fence = ""
            continue
        if not fence and CONTENTS.fullmatch(line):
            following = next((value for value in lines[index + 1:] if value.strip()), "")
            return bool(re.match(r"^ {0,3}(?:[-+*]|\d+[.)])\s+\S", following))
    return False


def support_files(directory, root):
    roots = [directory / kind for kind in ("assets", "references", "scripts")]
    # Include tracked and new project files, but not ignored local artifacts.
    if (root / ".git").exists():
        paths = [path.relative_to(root).as_posix() for path in roots]
        listing = subprocess.check_output(
            ["git", "-C", root, "ls-files", "-z", "--cached", "--others",
             "--exclude-standard", "--", *paths]
        )
        yield from sorted({root / os.fsdecode(path) for path in listing.split(b"\0") if path})
    else:
        for support in roots:
            if not support.is_symlink():
                yield from sorted(support.rglob("*"))


def validate_support(directory, root, body, errors):
    document = (directory / "SKILL.md").relative_to(root).as_posix()
    readme = directory / "README.md"
    if readme.exists() or readme.is_symlink():
        errors.append(f"{readme.relative_to(root)}: move documentation to the category index or references")
    symlinks = set()
    for kind in ("assets", "references", "scripts"):
        support = directory / kind
        if support.is_symlink():
            symlinks.add(support)
    for file in support_files(directory, root):
        # A tracked child can remain in the index after its directory is replaced
        # by a symlink in the worktree. Never read through such a directory.
        inside_skill = [path for path in (file, *file.parents) if directory in path.parents]
        link = next((path for path in reversed(inside_skill) if path.is_symlink()), None)
        if link is not None:
            symlinks.add(link)
            continue
        if not file.is_file():
            continue
        path = file.relative_to(directory).as_posix()
        mention = rf"(?<![\w./-])(?:\./)?{re.escape(path)}(?![\w/-]|\.[\w.-])"
        if not re.search(mention, body):
            errors.append(f"{document}: missing pointer to {path}")
        # Code and binary assets don't need a Markdown contents list.
        if path.startswith("references/") and file.suffix.lower() == ".md":
            lines = file.read_text(encoding="utf-8").splitlines()
            if len(lines) > 100 and not starts_with_contents(lines):
                errors.append(f"{file.relative_to(root)}: start long Markdown references with a Contents list")
    for link in sorted(symlinks):
        errors.append(f"{link.relative_to(root)}: support paths must not be symlinks")


def validate(root):
    errors = []
    skills = set()
    for file in skill_files(root):
        path = file.parent.relative_to(root).as_posix()
        if not SKILL_PATH.fullmatch(path) or file.is_symlink():
            errors.append(f"{path}/SKILL.md: invalid skill path")
            continue
        skills.add(path)
        document = f"{path}/SKILL.md"
        slug = file.parent.name
        if len(slug) > 64 or any(reserved in slug for reserved in ("anthropic", "claude")):
            errors.append(f"{document}: invalid skill name")
        lines = file.read_text(encoding="utf-8").splitlines()
        if len(lines) >= 500:
            errors.append(f"{document}: must be shorter than 500 lines")
        if not lines or lines[0] != "---" or "---" not in lines[1:]:
            errors.append(f"{document}: missing YAML frontmatter")
            continue
        close = lines.index("---", 1)
        frontmatter = read_yaml("\n".join(lines[1:close]), document, errors)
        validate_frontmatter(frontmatter, document, slug, errors)
        validate_support(file.parent, root, "\n".join(lines[close + 1:]), errors)
        validate_ui(file.parent / "agents/openai.yaml", root, slug, errors)

    for name, count in sorted(Counter(path.rsplit("/", 1)[-1] for path in skills).items()):
        if count > 1:
            errors.append(f"duplicate skill name across categories: {name}")

    manifest_name = ".claude-plugin/plugin.json"
    manifest = json.loads((root / manifest_name).read_text(encoding="utf-8"))
    listed = manifest.get("skills") if isinstance(manifest, dict) else None
    entries = []
    if not isinstance(listed, list):
        errors.append(f"{manifest_name}: skills must be a list")
    else:
        for entry in listed:
            match = MANIFEST_PATH.fullmatch(entry) if isinstance(entry, str) else None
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
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")
    for problem in errors:
        print(problem)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
