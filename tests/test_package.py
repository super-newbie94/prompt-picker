import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from prompt_picker import __version__
from prompt_picker.cli import main


class PackageTests(unittest.TestCase):
    def test_package_declares_open_source_metadata(self):
        project_root = Path(__file__).resolve().parents[1]
        with (project_root / "pyproject.toml").open("rb") as source:
            project = tomllib.load(source)["project"]

        self.assertEqual(project.get("license"), "MIT")
        self.assertEqual(project.get("authors"), [{"name": "super-newbie94"}])
        self.assertEqual(
            project.get("urls", {}).get("Repository"),
            "https://github.com/super-newbie94/prompt-picker",
        )
        license_path = project_root / "LICENSE"
        self.assertTrue(license_path.is_file())
        self.assertIn(
            "Copyright (c) 2026 super-newbie94",
            license_path.read_text(encoding="utf-8"),
        )

    def test_console_commands_avoid_existing_macos_pp_command(self):
        project_root = Path(__file__).resolve().parents[1]
        with (project_root / "pyproject.toml").open("rb") as source:
            scripts = tomllib.load(source)["project"]["scripts"]

        self.assertEqual(scripts["prompt"], "prompt_picker.cli:main")
        self.assertEqual(scripts["pmt"], "prompt_picker.cli:main")
        self.assertNotIn("pp", scripts)

    def test_package_has_version_and_help(self):
        self.assertEqual(__version__, "0.1.0")
        with redirect_stdout(StringIO()):
            with self.assertRaises(SystemExit) as raised:
                main(["--help"])
        self.assertEqual(raised.exception.code, 0)

    def test_module_help_and_doctor_run_in_subprocess(self):
        project_root = Path(__file__).resolve().parents[1]
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(project_root / "src")
        environment["DEEPSEEK_API_KEY"] = "test-only-do-not-use"
        with tempfile.TemporaryDirectory() as home:
            environment["HOME"] = home
            help_result = subprocess.run(
                [sys.executable, "-m", "prompt_picker", "--help"],
                cwd=project_root,
                env=environment,
                text=True,
                capture_output=True,
                check=False,
            )
            help_alias_result = subprocess.run(
                [sys.executable, "-m", "prompt_picker", "help"],
                cwd=project_root,
                env=environment,
                text=True,
                capture_output=True,
                check=False,
            )
            doctor_result = subprocess.run(
                [sys.executable, "-m", "prompt_picker", "doctor"],
                cwd=project_root,
                env=environment,
                text=True,
                capture_output=True,
                check=False,
            )

        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn("搜索、复制", help_result.stdout)
        self.assertEqual(
            help_alias_result.returncode,
            0,
            help_alias_result.stderr,
        )
        self.assertIn("快速开始", help_alias_result.stdout)
        self.assertEqual(doctor_result.returncode, 0, doctor_result.stdout)
        self.assertIn("✓ fzf", doctor_result.stdout)
        self.assertIn("✓ 提示词目录", doctor_result.stdout)
        self.assertNotIn("test-only-do-not-use", doctor_result.stdout)


if __name__ == "__main__":
    unittest.main()
