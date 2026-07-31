import subprocess
import unittest
from pathlib import Path

from prompt_picker.library import PromptDocument
from prompt_picker.selector import SelectorError, select_prompt


def sample_prompts():
    return [
        PromptDocument(
            path=Path("/tmp/review.md"),
            title="代码审查",
            tags=("开发", "安全"),
            description="检查潜在风险",
            body="第一行\n第二行",
        ),
        PromptDocument(
            path=Path("/tmp/weekly.md"),
            title="周报生成",
            tags=("写作", "总结"),
            description="生成工作周报",
            body="整理\t本周素材",
        ),
    ]


class SelectorTests(unittest.TestCase):
    def test_builds_searchable_candidates_and_returns_selected_prompt(self):
        captured = {}

        def runner(args, **kwargs):
            captured["args"] = args
            captured["kwargs"] = kwargs
            candidates = kwargs["input"].splitlines()
            captured["candidates"] = candidates
            preview_path = Path(candidates[0].split("\t")[5])
            captured["preview"] = preview_path.read_text(encoding="utf-8")
            return subprocess.CompletedProcess(
                args=args,
                returncode=0,
                stdout=candidates[1] + "\n",
            )

        selected = select_prompt(sample_prompts(), "代码", runner=runner)

        self.assertEqual(selected.title, "周报生成")
        self.assertIn("--query", captured["args"])
        query_index = captured["args"].index("--query")
        self.assertEqual(captured["args"][query_index + 1], "代码")
        self.assertIn("--preview-window=right:60%:wrap", captured["args"])
        self.assertIn("--with-nth=2,3,4,5", captured["args"])
        self.assertIn("--nth=1,2,3,4", captured["args"])
        self.assertIn("代码审查\t开发 · 安全\t检查潜在风险", captured["candidates"][0])
        self.assertIn("第一行 第二行", captured["candidates"][0])
        self.assertIn("标题：代码审查", captured["preview"])
        self.assertIn("第一行\n第二行", captured["preview"])
        self.assertEqual(captured["kwargs"]["stdout"], subprocess.PIPE)

    def test_cancel_returns_none(self):
        def runner(args, **kwargs):
            return subprocess.CompletedProcess(args=args, returncode=130, stdout="")

        self.assertIsNone(select_prompt(sample_prompts(), runner=runner))

    def test_no_match_returns_none(self):
        def runner(args, **kwargs):
            return subprocess.CompletedProcess(args=args, returncode=1, stdout="")

        self.assertIsNone(select_prompt(sample_prompts(), runner=runner))

    def test_missing_fzf_has_install_hint(self):
        def runner(args, **kwargs):
            raise FileNotFoundError("fzf")

        with self.assertRaisesRegex(SelectorError, "brew install fzf"):
            select_prompt(sample_prompts(), runner=runner)

    def test_unexpected_fzf_failure_is_an_error(self):
        def runner(args, **kwargs):
            return subprocess.CompletedProcess(args=args, returncode=2, stdout="")

        with self.assertRaisesRegex(SelectorError, "fzf"):
            select_prompt(sample_prompts(), runner=runner)


if __name__ == "__main__":
    unittest.main()
