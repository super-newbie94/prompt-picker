import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from prompt_picker.library import (
    PromptDocument,
    PromptFormatError,
    body_digest,
    find_duplicate,
    load_library,
    next_available_path,
    normalize_body,
    parse_document,
    render_document,
    sanitize_filename,
    save_document,
)


class LibraryFormatTests(unittest.TestCase):
    def test_parses_chinese_frontmatter_and_mixed_tag_delimiters(self):
        document = parse_document(
            "---\n"
            "title: 代码审查\n"
            "tags: 开发, review，安全\n"
            "description: 检查风险\n"
            "---\n\n"
            "原始正文\n",
            Path("review.md"),
        )

        self.assertEqual(document.title, "代码审查")
        self.assertEqual(document.tags, ("开发", "review", "安全"))
        self.assertEqual(document.description, "检查风险")
        self.assertEqual(document.body, "原始正文")

    def test_rendered_document_round_trips(self):
        original = PromptDocument(
            path=Path("weekly.md"),
            title="周报生成",
            tags=("写作", "总结"),
            description="根据素材生成周报",
            body="第一行\n\n第二行",
        )

        parsed = parse_document(render_document(original), original.path)

        self.assertEqual(parsed, original)

    def test_search_text_contains_all_searchable_fields(self):
        document = PromptDocument(
            path=Path("review.md"),
            title="代码审查",
            tags=("开发", "安全"),
            description="检查潜在风险",
            body="分析代码",
        )

        self.assertEqual(
            document.search_text,
            "代码审查 开发 安全 检查潜在风险 分析代码",
        )

    def test_rejects_missing_title(self):
        with self.assertRaisesRegex(PromptFormatError, "title"):
            parse_document(
                "---\ntags: 开发\ndescription: 描述\n---\n\n正文",
                Path("bad.md"),
            )

    def test_rejects_missing_closing_delimiter(self):
        with self.assertRaisesRegex(PromptFormatError, "结束"):
            parse_document("---\ntitle: 标题\n正文", Path("bad.md"))

    def test_rejects_unknown_frontmatter_key(self):
        with self.assertRaisesRegex(PromptFormatError, "未知字段"):
            parse_document(
                "---\ntitle: 标题\ncategory: 开发\n---\n\n正文",
                Path("bad.md"),
            )

    def test_rejects_duplicate_frontmatter_key(self):
        with self.assertRaisesRegex(PromptFormatError, "重复字段"):
            parse_document(
                "---\ntitle: 标题\ntitle: 第二个标题\n---\n\n正文",
                Path("bad.md"),
            )

    def test_rejects_empty_body(self):
        with self.assertRaisesRegex(PromptFormatError, "正文"):
            parse_document("---\ntitle: 标题\n---\n\n", Path("bad.md"))


class LibraryStorageTests(unittest.TestCase):
    def test_load_library_recurses_sorts_and_reports_invalid_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            nested = root / "writing"
            nested.mkdir()
            (nested / "weekly.md").write_text(
                "---\ntitle: 周报\ntags: 写作\ndescription: 总结\n---\n\n正文",
                encoding="utf-8",
            )
            (root / "review.md").write_text(
                "---\ntitle: Code Review\ntags: 开发\ndescription: 审查\n---\n\nBody",
                encoding="utf-8",
            )
            (root / "broken.md").write_text("not frontmatter", encoding="utf-8")
            (root / "ignored.txt").write_text("ignored", encoding="utf-8")

            prompts, warnings = load_library(root)

            self.assertEqual([item.title for item in prompts], ["Code Review", "周报"])
            self.assertEqual(len(warnings), 1)
            self.assertIn("broken.md", warnings[0])

    def test_normalized_body_and_digest_ignore_transport_whitespace(self):
        first = "\r\n  第一行\r\n第二行  \r\n"
        second = "第一行\n第二行"

        self.assertEqual(normalize_body(first), second)
        self.assertEqual(body_digest(first), body_digest(second))

    def test_find_duplicate_returns_existing_path(self):
        prompt = PromptDocument(
            path=Path("existing.md"),
            title="标题",
            tags=(),
            description="",
            body="正文",
        )

        self.assertEqual(find_duplicate([prompt], "\n正文\n"), prompt.path)
        self.assertIsNone(find_duplicate([prompt], "另一条正文"))

    def test_sanitize_filename_keeps_chinese_and_removes_unsafe_characters(self):
        self.assertEqual(sanitize_filename("代码/审查: 安全"), "代码-审查-安全")

    def test_sanitize_filename_uses_timestamp_when_title_has_no_safe_characters(self):
        value = sanitize_filename(
            "///",
            now=datetime(2026, 7, 31, 9, 8, 7),
        )

        self.assertEqual(value, "prompt-20260731-090807")

    def test_next_available_path_adds_a_suffix(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "代码审查.md").touch()

            result = next_available_path(root, "代码审查")

            self.assertEqual(result, root / "代码审查-2.md")

    def test_save_document_creates_valid_file_without_overwriting(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            first = save_document(
                root,
                title="代码审查",
                tags=("开发", "安全"),
                description="检查风险",
                body="\n原始正文\n",
            )
            second = save_document(
                root,
                title="代码审查",
                tags=("开发",),
                description="另一个描述",
                body="另一条正文",
            )

            self.assertEqual(first.name, "代码审查.md")
            self.assertEqual(second.name, "代码审查-2.md")
            parsed = parse_document(first.read_text(encoding="utf-8"), first)
            self.assertEqual(parsed.body, "原始正文")
            self.assertEqual(parsed.tags, ("开发", "安全"))
            self.assertEqual(list(root.glob(".*.tmp")), [])


if __name__ == "__main__":
    unittest.main()
