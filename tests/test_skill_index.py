import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.validate_skill_index import validate


class SkillIndexTest(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.put("wiki/core/SKILL.md", "---\nname: core\ndescription: Sample.\n---\n")
        self.put("README.md", "| **[core](wiki/core/)** | Notes |\n")
        self.put("README.zh-CN.md", "| **[core](./wiki/core/SKILL.md)** | 笔记 |\n")
        self.put("wiki/README.md", "| [core](core/SKILL.md) | Notes |\n")
        self.manifest("./wiki/core")

    def put(self, path, content):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf-8")

    def manifest(self, *paths):
        self.put(".claude-plugin/plugin.json", json.dumps({"skills": paths}))

    def test_canonical_skill(self):
        self.assertEqual(validate(self.root), [])

    def test_unlisted_skill_detected_in_all_indexes(self):
        self.put("wiki/new/SKILL.md", "---\nname: new\n---\n")
        self.assertEqual(validate(self.root), [
            ".claude-plugin/plugin.json: missing wiki/new",
            "README.md: missing wiki/new",
            "README.zh-CN.md: missing wiki/new",
            "wiki/README.md: missing wiki/new",
        ])

    def test_duplicate_stale_and_invalid_manifest_entries(self):
        self.manifest("./wiki/core", "wiki/core", "wiki/gone", "../wiki/core")
        self.assertEqual(validate(self.root), [
            ".claude-plugin/plugin.json: invalid skill path '../wiki/core'",
            ".claude-plugin/plugin.json: unknown wiki/gone",
            ".claude-plugin/plugin.json: duplicate wiki/core",
        ])

    def test_wrong_depth_cannot_hide_an_unlisted_skill(self):
        self.put("wiki/nested/folder/SKILL.md", "---\nname: folder\n---\n")
        self.put(".git/private/SKILL.md", "ignore Git metadata")
        self.assertEqual(validate(self.root), [
            "wiki/nested/folder/SKILL.md: invalid skill path",
        ])

    def test_wrong_frontmatter_name(self):
        self.put("wiki/core/SKILL.md", "---\nname: other\n---\n")
        self.assertEqual(validate(self.root), [
            "wiki/core/SKILL.md: name must match core",
        ])

    def test_duplicate_and_stale_markdown_rows(self):
        self.put("wiki/README.md", "| [core](core/SKILL.md) | A |\n"
                 "| [core](core/) | B |\n| [gone](gone/SKILL.md) | X |\n")
        self.assertEqual(validate(self.root), [
            "wiki/README.md: unknown wiki/gone",
            "wiki/README.md: duplicate wiki/core",
        ])

    def test_wrong_markdown_label(self):
        self.put("README.zh-CN.md", "| [wrong](wiki/core/) | X |\n")
        self.assertEqual(validate(self.root), [
            "README.zh-CN.md: label 'wrong' does not match wiki/core",
        ])

    def test_yaml_name_can_have_an_inline_comment(self):
        self.put("wiki/core/SKILL.md", "---\nname: core # canonical\n---\n")
        self.assertEqual(validate(self.root), [])

    def test_continued_yaml_name_uses_the_decoded_value(self):
        self.put("wiki/core/SKILL.md", "---\nname: core\n  extra\n---\n")
        self.assertEqual(validate(self.root), [
            "wiki/core/SKILL.md: name must match core",
        ])

    def test_duplicate_yaml_name_is_rejected(self):
        self.put("wiki/core/SKILL.md", "---\nname: other\nname: core\n---\n")
        self.assertEqual(validate(self.root), [
            "wiki/core/SKILL.md: name must match core",
        ])

    def test_stale_category_index_after_last_skill_removed(self):
        (self.root / "wiki/core/SKILL.md").unlink()
        self.manifest()
        self.put("README.md", "# Empty English index")
        self.put("README.zh-CN.md", "# Empty Chinese index")
        self.assertEqual(validate(self.root), [
            "wiki/README.md: unknown wiki/core",
        ])

    def test_category_index_is_optional(self):
        (self.root / "wiki/README.md").unlink()
        self.assertEqual(validate(self.root), [])
