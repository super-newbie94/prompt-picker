import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from prompt_picker.clipboard import ClipboardError
from prompt_picker.cli import add_command, doctor_command, main, search_command
from prompt_picker.deepseek import DeepSeekError, PromptMetadata
from prompt_picker.library import PromptDocument
from prompt_picker.selector import SelectorError


def sample_prompt():
    return PromptDocument(
        path=Path("/tmp/review.md"),
        title="代码审查",
        tags=("开发", "安全"),
        description="检查风险",
        body="原始正文",
    )


class CommandRoutingTests(unittest.TestCase):
    @patch("prompt_picker.cli.default_prompt_dir")
    @patch("prompt_picker.cli.search_command")
    def test_no_arguments_opens_search_with_empty_query(self, search, prompt_dir):
        prompt_dir.return_value = Path("/tmp/prompts")
        search.return_value = 0

        result = main([])

        self.assertEqual(result, 0)
        search.assert_called_once_with("", Path("/tmp/prompts"))

    @patch("prompt_picker.cli.default_prompt_dir")
    @patch("prompt_picker.cli.search_command")
    def test_words_become_initial_search_query(self, search, prompt_dir):
        prompt_dir.return_value = Path("/tmp/prompts")
        search.return_value = 0

        result = main(["代码", "审查"])

        self.assertEqual(result, 0)
        search.assert_called_once_with("代码 审查", Path("/tmp/prompts"))

    @patch("prompt_picker.cli.default_prompt_dir")
    @patch("prompt_picker.cli.add_command")
    def test_add_stdin_routes_to_add_command(self, add, prompt_dir):
        prompt_dir.return_value = Path("/tmp/prompts")
        add.return_value = 0

        result = main(["add", "--stdin"])

        self.assertEqual(result, 0)
        add.assert_called_once_with(use_stdin=True, root=Path("/tmp/prompts"))

    @patch("prompt_picker.cli.default_prompt_dir")
    @patch("prompt_picker.cli.doctor_command")
    def test_doctor_routes_to_doctor_command(self, doctor, prompt_dir):
        prompt_dir.return_value = Path("/tmp/prompts")
        doctor.return_value = 0

        result = main(["doctor"])

        self.assertEqual(result, 0)
        doctor.assert_called_once_with(Path("/tmp/prompts"))


class HelpTests(unittest.TestCase):
    @patch("prompt_picker.cli.search_command")
    def test_help_alias_prints_help_without_searching(self, search):
        stdout = io.StringIO()

        with redirect_stdout(stdout):
            with self.assertRaises(SystemExit) as raised:
                main(["help"])

        self.assertEqual(raised.exception.code, 0)
        self.assertIn("快速开始", stdout.getvalue())
        self.assertIn("prompt add", stdout.getvalue())
        self.assertIn("prompt doctor", stdout.getvalue())
        search.assert_not_called()

    def test_root_help_explains_key_storage_and_repository(self):
        stdout = io.StringIO()

        with redirect_stdout(stdout):
            with self.assertRaises(SystemExit) as raised:
                main(["--help"])

        self.assertEqual(raised.exception.code, 0)
        output = stdout.getvalue()
        self.assertIn("DEEPSEEK_API_KEY", output)
        self.assertIn("~/.config/prompt-picker/prompts/", output)
        self.assertIn("github.com/super-newbie94/prompt-picker", output)

    def test_add_help_explains_both_input_modes(self):
        stdout = io.StringIO()

        with redirect_stdout(stdout):
            with self.assertRaises(SystemExit) as raised:
                main(["add", "--help"])

        self.assertEqual(raised.exception.code, 0)
        output = stdout.getvalue()
        self.assertIn("剪贴板", output)
        self.assertIn("--stdin", output)
        self.assertIn("DEEPSEEK_API_KEY", output)

    def test_doctor_help_lists_checks(self):
        stdout = io.StringIO()

        with redirect_stdout(stdout):
            with self.assertRaises(SystemExit) as raised:
                main(["doctor", "--help"])

        self.assertEqual(raised.exception.code, 0)
        output = stdout.getvalue()
        self.assertIn("fzf", output)
        self.assertIn("提示词目录", output)


class SearchCommandTests(unittest.TestCase):
    @patch("prompt_picker.cli.write_clipboard")
    @patch("prompt_picker.cli.select_prompt")
    @patch("prompt_picker.cli.load_library")
    def test_selection_prints_body_and_copies_it(self, load, select, copy):
        load.return_value = ([sample_prompt()], ["损坏文件已跳过"])
        select.return_value = sample_prompt()
        stdout = io.StringIO()
        stderr = io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = search_command("代码", Path("/tmp/prompts"))

        self.assertEqual(result, 0)
        self.assertEqual(stdout.getvalue(), "原始正文\n")
        self.assertIn("损坏文件已跳过", stderr.getvalue())
        self.assertIn("已复制", stderr.getvalue())
        select.assert_called_once_with([sample_prompt()], "代码")
        copy.assert_called_once_with("原始正文")

    @patch("prompt_picker.cli.write_clipboard")
    @patch("prompt_picker.cli.select_prompt")
    @patch("prompt_picker.cli.load_library")
    def test_cancel_has_no_output(self, load, select, copy):
        load.return_value = ([sample_prompt()], [])
        select.return_value = None
        stdout = io.StringIO()

        with redirect_stdout(stdout):
            result = search_command("", Path("/tmp/prompts"))

        self.assertEqual(result, 0)
        self.assertEqual(stdout.getvalue(), "")
        copy.assert_not_called()

    @patch("prompt_picker.cli.load_library")
    def test_empty_library_explains_how_to_add(self, load):
        load.return_value = ([], [])
        stderr = io.StringIO()

        with redirect_stderr(stderr):
            result = search_command("", Path("/tmp/prompts"))

        self.assertEqual(result, 1)
        self.assertIn("prompt add", stderr.getvalue())

    @patch("prompt_picker.cli.select_prompt")
    @patch("prompt_picker.cli.load_library")
    def test_selector_error_is_reported(self, load, select):
        load.return_value = ([sample_prompt()], [])
        select.side_effect = SelectorError("请运行 brew install fzf")
        stderr = io.StringIO()

        with redirect_stderr(stderr):
            result = search_command("", Path("/tmp/prompts"))

        self.assertEqual(result, 1)
        self.assertIn("brew install fzf", stderr.getvalue())

    @patch("prompt_picker.cli.write_clipboard")
    @patch("prompt_picker.cli.select_prompt")
    @patch("prompt_picker.cli.load_library")
    def test_clipboard_error_does_not_print_body(self, load, select, copy):
        load.return_value = ([sample_prompt()], [])
        select.return_value = sample_prompt()
        copy.side_effect = ClipboardError("复制失败")
        stdout = io.StringIO()
        stderr = io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = search_command("", Path("/tmp/prompts"))

        self.assertEqual(result, 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("复制失败", stderr.getvalue())


class AddCommandTests(unittest.TestCase):
    def run_add(
        self,
        *,
        clipboard_text="原始\n正文",
        confirms=(True, True),
        api_key="test-key",
        use_stdin=False,
    ):
        root_context = tempfile.TemporaryDirectory()
        self.addCleanup(root_context.cleanup)
        root = Path(root_context.name)
        stdin = io.StringIO(clipboard_text)
        stdout = io.StringIO()
        stderr = io.StringIO()
        metadata = PromptMetadata(
            title="代码审查",
            tags=("开发", "安全"),
            description="检查风险",
        )
        environment = {"DEEPSEEK_API_KEY": api_key} if api_key is not None else {}
        patches = (
            patch("prompt_picker.cli.read_clipboard", return_value=clipboard_text),
            patch("prompt_picker.cli.confirm", side_effect=list(confirms)),
            patch("prompt_picker.cli.extract_metadata", return_value=metadata),
            patch(
                "prompt_picker.cli.save_document",
                return_value=root / "代码审查.md",
            ),
            patch.dict(os.environ, environment, clear=True),
            patch("sys.stdin", stdin),
        )
        active = [item.start() for item in patches]
        for item in reversed(patches):
            self.addCleanup(item.stop)
        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = add_command(use_stdin=use_stdin, root=root)
        return {
            "result": result,
            "root": root,
            "stdout": stdout.getvalue(),
            "stderr": stderr.getvalue(),
            "read": active[0],
            "confirm": active[1],
            "extract": active[2],
            "save": active[3],
        }

    def test_clipboard_add_preserves_body_when_saving(self):
        outcome = self.run_add(clipboard_text="\n原始\n正文\n")

        self.assertEqual(outcome["result"], 0)
        outcome["read"].assert_called_once_with()
        outcome["extract"].assert_called_once_with("原始\n正文", "test-key")
        outcome["save"].assert_called_once_with(
            outcome["root"],
            title="代码审查",
            tags=("开发", "安全"),
            description="检查风险",
            body="原始\n正文",
        )
        self.assertIn("标题：代码审查", outcome["stderr"])
        self.assertIn("标签：开发 · 安全", outcome["stderr"])
        self.assertIn("描述：检查风险", outcome["stderr"])
        self.assertIn("原始\n正文", outcome["stderr"])
        self.assertIn("已保存", outcome["stderr"])

    def test_stdin_add_does_not_read_clipboard(self):
        outcome = self.run_add(use_stdin=True, clipboard_text="终端输入")

        self.assertEqual(outcome["result"], 0)
        outcome["read"].assert_not_called()
        outcome["extract"].assert_called_once_with("终端输入", "test-key")

    def test_empty_input_fails_before_api(self):
        outcome = self.run_add(clipboard_text=" \n ")

        self.assertEqual(outcome["result"], 1)
        outcome["extract"].assert_not_called()
        self.assertIn("为空", outcome["stderr"])

    def test_duplicate_fails_before_api(self):
        existing = sample_prompt()
        with (
            tempfile.TemporaryDirectory() as directory,
            patch("prompt_picker.cli.read_clipboard", return_value="\n原始正文\n"),
            patch("prompt_picker.cli.load_library", return_value=([existing], [])),
            patch("prompt_picker.cli.extract_metadata") as extract,
            redirect_stderr(stderr := io.StringIO()),
        ):
            result = add_command(use_stdin=False, root=Path(directory))

        self.assertEqual(result, 1)
        extract.assert_not_called()
        self.assertIn("review.md", stderr.getvalue())

    def test_missing_api_key_fails_before_confirmation(self):
        outcome = self.run_add(api_key=None)

        self.assertEqual(outcome["result"], 1)
        outcome["confirm"].assert_not_called()
        outcome["extract"].assert_not_called()
        self.assertIn("DEEPSEEK_API_KEY", outcome["stderr"])

    def test_declining_disclosure_does_not_call_api(self):
        outcome = self.run_add(confirms=(False,))

        self.assertEqual(outcome["result"], 0)
        outcome["extract"].assert_not_called()
        outcome["save"].assert_not_called()

    def test_declining_save_does_not_write(self):
        outcome = self.run_add(confirms=(True, False))

        self.assertEqual(outcome["result"], 0)
        outcome["extract"].assert_called_once()
        outcome["save"].assert_not_called()

    def test_deepseek_error_does_not_leak_key_or_body(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch("prompt_picker.cli.read_clipboard", return_value="敏感正文"),
            patch("prompt_picker.cli.confirm", return_value=True),
            patch(
                "prompt_picker.cli.extract_metadata",
                side_effect=DeepSeekError("网络错误"),
            ),
            patch.dict(
                os.environ,
                {"DEEPSEEK_API_KEY": "secret-key"},
                clear=True,
            ),
            redirect_stderr(stderr := io.StringIO()),
        ):
            result = add_command(use_stdin=False, root=Path(directory))

        self.assertEqual(result, 1)
        self.assertIn("网络错误", stderr.getvalue())
        self.assertNotIn("secret-key", stderr.getvalue())
        self.assertNotIn("敏感正文", stderr.getvalue())

    def test_storage_error_is_reported_without_body(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch("prompt_picker.cli.read_clipboard", return_value="敏感正文"),
            patch("prompt_picker.cli.confirm", side_effect=[True, True]),
            patch(
                "prompt_picker.cli.extract_metadata",
                return_value=PromptMetadata("标题", ("标签",), "描述"),
            ),
            patch(
                "prompt_picker.cli.save_document",
                side_effect=OSError("disk full"),
            ),
            patch.dict(
                os.environ,
                {"DEEPSEEK_API_KEY": "secret-key"},
                clear=True,
            ),
            redirect_stderr(stderr := io.StringIO()),
        ):
            result = add_command(use_stdin=False, root=Path(directory))

        self.assertEqual(result, 1)
        self.assertIn("保存", stderr.getvalue())
        error_lines = [
            line for line in stderr.getvalue().splitlines() if line.startswith("错误：")
        ]
        self.assertNotIn("敏感正文", "\n".join(error_lines))


class DoctorCommandTests(unittest.TestCase):
    def test_doctor_passes_without_printing_key(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch(
                "prompt_picker.cli.shutil.which",
                side_effect=lambda name: f"/usr/bin/{name}",
            ),
            patch.dict(
                os.environ,
                {"DEEPSEEK_API_KEY": "secret-value"},
                clear=True,
            ),
            redirect_stdout(stdout := io.StringIO()),
        ):
            result = doctor_command(Path(directory) / "prompts")

        self.assertEqual(result, 0)
        self.assertIn("Python", stdout.getvalue())
        self.assertIn("fzf", stdout.getvalue())
        self.assertIn("pbcopy", stdout.getvalue())
        self.assertIn("pbpaste", stdout.getvalue())
        self.assertIn("DEEPSEEK_API_KEY", stdout.getvalue())
        self.assertNotIn("secret-value", stdout.getvalue())

    def test_doctor_fails_when_dependency_is_missing(self):
        def lookup(name):
            return None if name == "fzf" else f"/usr/bin/{name}"

        with (
            tempfile.TemporaryDirectory() as directory,
            patch("prompt_picker.cli.shutil.which", side_effect=lookup),
            patch.dict(
                os.environ,
                {"DEEPSEEK_API_KEY": "test-key"},
                clear=True,
            ),
            redirect_stdout(stdout := io.StringIO()),
        ):
            result = doctor_command(Path(directory) / "prompts")

        self.assertEqual(result, 1)
        self.assertIn("fzf", stdout.getvalue())
        self.assertIn("brew install fzf", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
