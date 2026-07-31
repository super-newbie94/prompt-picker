from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Sequence

from prompt_picker import __version__
from prompt_picker.clipboard import ClipboardError, read_clipboard, write_clipboard
from prompt_picker.deepseek import DeepSeekError, extract_metadata
from prompt_picker.library import (
    ensure_library,
    find_duplicate,
    load_library,
    normalize_body,
    save_document,
)
from prompt_picker.selector import SelectorError, select_prompt


PROJECT_URL = "https://github.com/super-newbie94/prompt-picker"
PROMPT_DIR_DISPLAY = "~/.config/prompt-picker/prompts/"

ROOT_HELP = f"""快速开始：
  prompt                  浏览并选择提示词
  prompt 代码审查         使用关键词开始检索
  prompt add              从剪贴板添加一条提示词
  prompt add --stdin      从标准输入添加一条提示词
  prompt doctor           检查本机运行环境

选择提示词后，正文会输出到终端并复制到剪贴板。
搜索现有提示词完全离线；只有 prompt add 会在确认后把正文发送给 DeepSeek。
prompt add 需要环境变量 DEEPSEEK_API_KEY。

提示词目录：{PROMPT_DIR_DISPLAY}
项目主页：{PROJECT_URL}
"""

ADD_HELP = """输入方式：
  prompt add              从剪贴板读取一条完整提示词
  prompt add --stdin      从标准输入读取，直到 EOF
  pbpaste | prompt add --stdin

添加前会先确认是否把完整正文发送给 DeepSeek。DeepSeek 只提炼标题、标签
和描述，不改写正文；预览并再次确认后才保存。

需要环境变量 DEEPSEEK_API_KEY。现有提示词的搜索不需要该变量。
"""

DOCTOR_HELP = f"""检查项目：
  Python 3.11+、fzf、pbcopy、pbpaste
  DEEPSEEK_API_KEY 是否存在（不会显示内容）
  提示词目录是否可写：{PROMPT_DIR_DISPLAY}
"""


def default_prompt_dir() -> Path:
    return Path.home() / ".config" / "prompt-picker" / "prompts"


def _error(message: str) -> None:
    print(f"错误：{message}", file=sys.stderr)


def search_command(query: str, root: Path) -> int:
    try:
        prompts, warnings = load_library(root)
    except OSError:
        _error(f"无法读取提示词目录：{root}")
        return 1

    for warning in warnings:
        print(f"警告：{warning}", file=sys.stderr)
    if not prompts:
        _error("提示词库为空；复制一条提示词后运行 prompt add")
        return 1

    try:
        selected = select_prompt(prompts, query)
        if selected is None:
            return 0
        write_clipboard(selected.body)
    except (SelectorError, ClipboardError) as error:
        _error(str(error))
        return 1

    print(selected.body)
    print(f"已复制：{selected.title}", file=sys.stderr)
    return 0


def confirm(message: str) -> bool:
    prompt_text = f"{message} [y/N] "
    try:
        with open("/dev/tty", "r+", encoding="utf-8", buffering=1) as terminal:
            terminal.write(prompt_text)
            terminal.flush()
            response = terminal.readline()
    except OSError:
        print(prompt_text, end="", file=sys.stderr, flush=True)
        response = sys.stdin.readline()
    return response.strip().casefold() in {"y", "yes", "是"}


def add_command(*, use_stdin: bool, root: Path) -> int:
    try:
        source = sys.stdin.read() if use_stdin else read_clipboard()
    except ClipboardError as error:
        _error(str(error))
        return 1

    body = normalize_body(source)
    if not body:
        _error("提示词正文为空，请先复制或输入一条完整提示词")
        return 1

    try:
        prompts, warnings = load_library(root)
    except OSError:
        _error(f"无法读取提示词目录：{root}")
        return 1
    for warning in warnings:
        print(f"警告：{warning}", file=sys.stderr)

    duplicate = find_duplicate(prompts, body)
    if duplicate is not None:
        _error(f"提示词已存在：{duplicate}")
        return 1

    api_key = os.environ.get("DEEPSEEK_API_KEY", "")
    if not api_key:
        _error("缺少 DEEPSEEK_API_KEY，无法提炼提示词元数据")
        return 1

    if not confirm("完整提示词正文将发送给 DeepSeek，是否继续？"):
        print("已取消，未发送或保存任何内容", file=sys.stderr)
        return 0

    try:
        metadata = extract_metadata(body, api_key)
    except DeepSeekError as error:
        _error(str(error))
        return 1

    print("", file=sys.stderr)
    print(f"标题：{metadata.title}", file=sys.stderr)
    print(
        f"标签：{' · '.join(metadata.tags)}",
        file=sys.stderr,
    )
    print(f"描述：{metadata.description}", file=sys.stderr)
    print("", file=sys.stderr)
    print("正文预览：", file=sys.stderr)
    print(body, file=sys.stderr)
    print("", file=sys.stderr)

    if not confirm("确认保存到提示词库？"):
        print("已取消，未保存文件", file=sys.stderr)
        return 0

    try:
        destination = save_document(
            root,
            title=metadata.title,
            tags=metadata.tags,
            description=metadata.description,
            body=body,
        )
    except (OSError, ValueError):
        _error("保存提示词失败，请检查提示词目录权限和可用空间")
        return 1

    print(f"已保存：{destination}", file=sys.stderr)
    return 0


def doctor_command(root: Path) -> int:
    checks: list[tuple[str, bool, str]] = []
    checks.append(
        (
            "Python 3.11+",
            sys.version_info >= (3, 11),
            "请安装 Python 3.11 或更高版本",
        )
    )
    checks.append(
        (
            "fzf",
            shutil.which("fzf") is not None,
            "请运行：brew install fzf",
        )
    )
    checks.append(
        (
            "pbcopy",
            shutil.which("pbcopy") is not None,
            "当前系统缺少 macOS pbcopy",
        )
    )
    checks.append(
        (
            "pbpaste",
            shutil.which("pbpaste") is not None,
            "当前系统缺少 macOS pbpaste",
        )
    )
    checks.append(
        (
            "DEEPSEEK_API_KEY",
            bool(os.environ.get("DEEPSEEK_API_KEY")),
            "请设置 DEEPSEEK_API_KEY；检索功能仍可离线使用",
        )
    )

    writable = False
    directory_hint = f"无法写入提示词目录：{root}"
    try:
        ensure_library(root)
        with tempfile.NamedTemporaryFile(dir=root):
            writable = True
    except OSError:
        writable = False
    checks.append(("提示词目录", writable, directory_hint))

    for name, passed, hint in checks:
        if passed:
            print(f"✓ {name}")
        else:
            print(f"✗ {name} — {hint}")
    return 0 if all(passed for _, passed, _ in checks) else 1


def _root_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="prompt",
        description="搜索、复制并整理本地 Markdown 提示词",
        epilog=ROOT_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument("query", nargs="*", help="用于预填检索的关键词")
    return parser


def _add_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="prompt add",
        description="从剪贴板或标准输入读取一条提示词并提炼元数据",
        epilog=ADD_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--stdin",
        action="store_true",
        help="从标准输入读取，直到 EOF",
    )
    return parser


def _doctor_parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(
        prog="prompt doctor",
        description="检查 Prompt Picker 运行环境",
        epilog=DOCTOR_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    root = default_prompt_dir()

    if arguments == ["help"]:
        arguments = ["--help"]

    if arguments and arguments[0] == "add":
        parser = _add_parser()
        options = parser.parse_args(arguments[1:])
        return add_command(use_stdin=options.stdin, root=root)

    if arguments and arguments[0] == "doctor":
        parser = _doctor_parser()
        parser.parse_args(arguments[1:])
        return doctor_command(root)

    options = _root_parser().parse_args(arguments)
    return search_command(" ".join(options.query), root)
