import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class EndToEndSearchTests(unittest.TestCase):
    def test_search_outputs_body_copies_it_and_passes_initial_query(self):
        project_root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            home = temporary / "home"
            prompt_root = home / ".config" / "prompt-picker" / "prompts"
            prompt_root.mkdir(parents=True)
            (prompt_root / "review.md").write_text(
                "---\n"
                "title: 代码审查\n"
                "tags: 开发, review, 安全\n"
                "description: 检查风险\n"
                "---\n\n"
                "原始正文\n",
                encoding="utf-8",
            )

            fake_bin = temporary / "bin"
            fake_bin.mkdir()
            query_file = temporary / "query.txt"
            copy_file = temporary / "clipboard.txt"

            fake_fzf = fake_bin / "fzf"
            fake_fzf.write_text(
                "#!/usr/bin/env python3\n"
                "import os, sys\n"
                "args = sys.argv[1:]\n"
                "query = args[args.index('--query') + 1]\n"
                "open(os.environ['FZF_QUERY_FILE'], 'w', encoding='utf-8').write(query)\n"
                "candidates = sys.stdin.read().splitlines()\n"
                "if candidates:\n"
                "    print(candidates[0])\n",
                encoding="utf-8",
            )
            fake_fzf.chmod(0o755)

            fake_pbcopy = fake_bin / "pbcopy"
            fake_pbcopy.write_text(
                "#!/usr/bin/env python3\n"
                "import os, sys\n"
                "open(os.environ['COPY_FILE'], 'w', encoding='utf-8').write(sys.stdin.read())\n",
                encoding="utf-8",
            )
            fake_pbcopy.chmod(0o755)

            environment = os.environ.copy()
            environment.update(
                {
                    "HOME": str(home),
                    "PATH": f"{fake_bin}{os.pathsep}{environment['PATH']}",
                    "PYTHONPATH": str(project_root / "src"),
                    "FZF_QUERY_FILE": str(query_file),
                    "COPY_FILE": str(copy_file),
                }
            )
            installed_command = os.environ.get("PROMPT_PICKER_E2E_COMMAND")
            command = (
                [installed_command, "代码"]
                if installed_command
                else [sys.executable, "-m", "prompt_picker", "代码"]
            )
            result = subprocess.run(
                command,
                cwd=project_root,
                env=environment,
                text=True,
                capture_output=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "原始正文\n")
            self.assertEqual(copy_file.read_text(encoding="utf-8"), "原始正文")
            self.assertEqual(query_file.read_text(encoding="utf-8"), "代码")
            self.assertNotIn("title:", result.stdout)
            self.assertIn("已复制：代码审查", result.stderr)


if __name__ == "__main__":
    unittest.main()
