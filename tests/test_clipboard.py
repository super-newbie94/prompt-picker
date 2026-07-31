import subprocess
import unittest
from unittest.mock import patch

from prompt_picker.clipboard import ClipboardError, read_clipboard, write_clipboard


class ClipboardTests(unittest.TestCase):
    @patch("prompt_picker.clipboard.subprocess.run")
    def test_reads_text_from_pbpaste(self, run):
        run.return_value = subprocess.CompletedProcess(
            args=["pbpaste"],
            returncode=0,
            stdout="中文提示词",
            stderr="",
        )

        result = read_clipboard()

        self.assertEqual(result, "中文提示词")
        run.assert_called_once_with(
            ["pbpaste"],
            check=True,
            text=True,
            capture_output=True,
        )

    @patch("prompt_picker.clipboard.subprocess.run")
    def test_writes_text_to_pbcopy(self, run):
        run.return_value = subprocess.CompletedProcess(
            args=["pbcopy"],
            returncode=0,
            stdout="",
            stderr="",
        )

        write_clipboard("中文正文")

        run.assert_called_once_with(
            ["pbcopy"],
            check=True,
            text=True,
            input="中文正文",
            capture_output=True,
        )

    @patch("prompt_picker.clipboard.subprocess.run")
    def test_missing_clipboard_command_has_safe_error(self, run):
        run.side_effect = FileNotFoundError("pbpaste")

        with self.assertRaisesRegex(ClipboardError, "pbpaste"):
            read_clipboard()

    @patch("prompt_picker.clipboard.subprocess.run")
    def test_failed_copy_does_not_include_clipboard_body(self, run):
        run.side_effect = subprocess.CalledProcessError(
            returncode=1,
            cmd=["pbcopy"],
            stderr="failed",
        )

        with self.assertRaises(ClipboardError) as raised:
            write_clipboard("绝不能出现在错误里的正文")

        self.assertNotIn("绝不能出现在错误里的正文", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
