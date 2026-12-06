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
        self.put("wiki/new/SKILL.md", "---\nname: new\ndescription: Sample.\n---\n")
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
        self.put("wiki/core/SKILL.md", "---\nname: other\ndescription: Sample.\n---\n")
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
        self.put("wiki/core/SKILL.md", "---\nname: core # canonical\ndescription: Sample.\n---\n")
        self.assertEqual(validate(self.root), [])

    def test_continued_yaml_name_uses_the_decoded_value(self):
        self.put("wiki/core/SKILL.md", "---\nname: core\n  extra\ndescription: Sample.\n---\n")
        self.assertEqual(validate(self.root), [
            "wiki/core/SKILL.md: name must match core",
        ])

    def test_duplicate_yaml_name_is_rejected(self):
        self.put("wiki/core/SKILL.md", "---\nname: other\nname: core\ndescription: Sample.\n---\n")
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

    def test_frontmatter_requires_plain_string_keys_and_nonempty_description(self):
        for description in ["", "description: null", "description: true",
                            "description: [sample]", "description: Sample.\nmetadata: null",
                            "description: Sample.\ndescription: Second."]:
            with self.subTest(description=description):
                self.put("wiki/core/SKILL.md", f"---\nname: core\n{description}\n---\n")
                self.assertTrue(validate(self.root))

    def test_description_uses_yaml_value_and_inclusive_cap(self):
        text = "x" * 250
        self.put("wiki/core/SKILL.md", f"---\nname: core\ndescription: '{text}' # note\n---\n")
        self.assertEqual(validate(self.root), [])
        self.put("wiki/core/SKILL.md", f"---\nname: core\ndescription: >-\n  {text}\n  tail\n---\n")
        self.assertIn("wiki/core/SKILL.md: description must be 1–250 characters", validate(self.root))

    def test_name_limit_and_reserved_substrings(self):
        for name in ["x" * 65, "my-claude-tool", "anthropic-notes"]:
            with self.subTest(name=name):
                self.put(f"wiki/{name}/SKILL.md", f"---\nname: {name}\ndescription: Sample.\n---\n")
                self.assertIn(f"wiki/{name}/SKILL.md: invalid skill name", validate(self.root))

    def test_no_skill_readme_and_under_500_total_lines(self):
        p = self.root / "wiki/core/SKILL.md"
        p.write_text(p.read_text() + "text\n" * 495, encoding="utf-8")
        self.assertEqual(validate(self.root), [])
        p.write_text(p.read_text() + "text\n", encoding="utf-8")
        self.put("wiki/core/README.md", "# Not a category index")
        self.assertEqual(validate(self.root), [
            "wiki/core/SKILL.md: must be shorter than 500 lines",
            "wiki/core/README.md: move documentation to the category index or references",
        ])

    def test_support_file_needs_full_path_not_basename_or_prefix(self):
        self.put("wiki/core/scripts/nested/helper.py", "# fixture")
        p = self.root / "wiki/core/SKILL.md"
        p.write_text(p.read_text() + "See helper.py and scripts/nested/helper.py.old.\n", encoding="utf-8")
        self.assertEqual(validate(self.root), [
            "wiki/core/SKILL.md: missing pointer to scripts/nested/helper.py",
        ])
        p.write_text(p.read_text() + "Run `python scripts/nested/helper.py`.\n", encoding="utf-8")
        self.assertEqual(validate(self.root), [])

    def test_optional_ui_requires_our_quoted_fields_and_exact_skill_mention(self):
        fixture = 'interface:\n  display_name: "Core"\n  short_description: "Build and maintain a wiki"\n'
        self.put("wiki/core/agents/openai.yaml", fixture + '  default_prompt: "Use $core-tools."\n')
        self.assertTrue(validate(self.root))
        self.put("wiki/core/agents/openai.yaml", fixture + '  default_prompt: Use $core.\n')
        self.assertTrue(validate(self.root))
        self.put("wiki/core/agents/openai.yaml", fixture + '  default_prompt: "Use $core."\n')
        self.assertEqual(validate(self.root), [])
        self.put("wiki/core/agents/openai.yaml", fixture + '  default_prompt: "Use $core."\n  default_prompt: "Use $core."\n')
        self.assertTrue(validate(self.root))

    def test_contents_heading_inside_a_code_block_does_not_count(self):
        small = "# Example\n\n```markdown\n## Contents\n- Example\n```\n"
        self.put("wiki/core/references/guide.md", small + "line\n" * 100)
        self.put("wiki/core/SKILL.md", "---\nname: core\ndescription: Sample.\n---\n"
                 "Use references/guide.md after setup.\n")
        self.assertIn("wiki/core/references/guide.md: start long Markdown references with a Contents list",
                      validate(self.root))
        self.put("wiki/core/references/guide.md", "## Contents\n\n- Setup\n\n" + small + "line\n" * 100)
        self.assertEqual(validate(self.root), [])

    def test_duplicate_skill_names_across_categories(self):
        self.put("tools/core/SKILL.md", "---\nname: core\ndescription: Sample.\n---\n")
        self.assertIn("duplicate skill name across categories: core", validate(self.root))
