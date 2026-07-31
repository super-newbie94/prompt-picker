from __future__ import annotations

import subprocess


class ClipboardError(RuntimeError):
    pass


def read_clipboard() -> str:
    try:
        result = subprocess.run(
            ["pbpaste"],
            check=True,
            text=True,
            capture_output=True,
        )
    except FileNotFoundError as error:
        raise ClipboardError("找不到 pbpaste，当前系统不支持读取 macOS 剪贴板") from error
    except subprocess.CalledProcessError as error:
        raise ClipboardError("读取 macOS 剪贴板失败") from error
    return result.stdout


def write_clipboard(text: str) -> None:
    try:
        subprocess.run(
            ["pbcopy"],
            check=True,
            text=True,
            input=text,
            capture_output=True,
        )
    except FileNotFoundError as error:
        raise ClipboardError("找不到 pbcopy，当前系统不支持写入 macOS 剪贴板") from error
    except subprocess.CalledProcessError as error:
        raise ClipboardError("写入 macOS 剪贴板失败") from error
