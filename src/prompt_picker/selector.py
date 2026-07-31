from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from typing import Callable, Sequence

from prompt_picker.library import PromptDocument


class SelectorError(RuntimeError):
    pass


def _flatten(value: str) -> str:
    return " ".join(value.replace("\t", " ").split())


def _preview(prompt: PromptDocument) -> str:
    tags = " · ".join(prompt.tags) or "无"
    description = prompt.description or "无"
    return (
        f"标题：{prompt.title}\n"
        f"标签：{tags}\n"
        f"描述：{description}\n"
        f"文件：{prompt.path}\n"
        "\n"
        f"{prompt.body}\n"
    )


def select_prompt(
    prompts: Sequence[PromptDocument],
    initial_query: str = "",
    runner: Callable = subprocess.run,
) -> PromptDocument | None:
    with tempfile.TemporaryDirectory(prefix="prompt-picker-") as directory:
        preview_root = Path(directory)
        candidates: list[str] = []
        for index, prompt in enumerate(prompts):
            preview_path = preview_root / f"{index}.txt"
            preview_path.write_text(_preview(prompt), encoding="utf-8")
            candidates.append(
                "\t".join(
                    (
                        str(index),
                        _flatten(prompt.title),
                        _flatten(" · ".join(prompt.tags)),
                        _flatten(prompt.description),
                        _flatten(prompt.body),
                        str(preview_path),
                    )
                )
            )

        command = [
            "fzf",
            "--delimiter=\t",
            "--with-nth=2,3,4,5",
            "--nth=1,2,3,4",
            "--preview=cat -- {6}",
            "--preview-window=right:60%:wrap",
            "--height=80%",
            "--layout=reverse",
            "--border",
            "--query",
            initial_query,
        ]
        try:
            result = runner(
                command,
                input="\n".join(candidates) + "\n",
                text=True,
                stdout=subprocess.PIPE,
                check=False,
            )
        except FileNotFoundError as error:
            raise SelectorError(
                "找不到 fzf，请先运行：brew install fzf"
            ) from error

    if result.returncode in {1, 130}:
        return None
    if result.returncode != 0:
        raise SelectorError(f"fzf 运行失败（退出码 {result.returncode}）")

    selected_line = (result.stdout or "").strip()
    if not selected_line:
        return None
    try:
        selected_index = int(selected_line.split("\t", 1)[0])
        return prompts[selected_index]
    except (ValueError, IndexError) as error:
        raise SelectorError("fzf 返回了无法识别的选择结果") from error
