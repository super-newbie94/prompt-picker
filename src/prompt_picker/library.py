from __future__ import annotations

import hashlib
import os
import re
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable, Sequence


class PromptFormatError(ValueError):
    pass


@dataclass(frozen=True)
class PromptDocument:
    path: Path
    title: str
    tags: tuple[str, ...]
    description: str
    body: str

    @property
    def search_text(self) -> str:
        return " ".join((self.title, *self.tags, self.description, self.body))


def _single_line(value: str) -> str:
    return " ".join(value.split())


def split_tags(value: str) -> tuple[str, ...]:
    result: list[str] = []
    seen: set[str] = set()
    for raw_tag in re.split(r"[,，]", value):
        tag = _single_line(raw_tag)
        if tag and tag not in seen:
            seen.add(tag)
            result.append(tag)
    return tuple(result)


def parse_document(text: str, path: Path) -> PromptDocument:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    if not lines or lines[0].strip() != "---":
        raise PromptFormatError(f"{path}: 缺少 Frontmatter 起始标记")

    closing_index = next(
        (index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---"),
        None,
    )
    if closing_index is None:
        raise PromptFormatError(f"{path}: 缺少 Frontmatter 结束标记")

    allowed_keys = {"title", "tags", "description"}
    values: dict[str, str] = {}
    for line in lines[1:closing_index]:
        if not line.strip():
            continue
        if ":" not in line:
            raise PromptFormatError(f"{path}: 无效 Frontmatter 行")
        key, raw_value = line.split(":", 1)
        key = key.strip()
        if key not in allowed_keys:
            raise PromptFormatError(f"{path}: 未知字段 {key}")
        if key in values:
            raise PromptFormatError(f"{path}: 重复字段 {key}")
        values[key] = raw_value.strip()

    title = _single_line(values.get("title", ""))
    if not title:
        raise PromptFormatError(f"{path}: title 不能为空")

    body = normalize_body("\n".join(lines[closing_index + 1 :]))
    if not body:
        raise PromptFormatError(f"{path}: 正文不能为空")

    return PromptDocument(
        path=path,
        title=title,
        tags=split_tags(values.get("tags", "")),
        description=_single_line(values.get("description", "")),
        body=body,
    )


def render_document(document: PromptDocument) -> str:
    title = _single_line(document.title)
    body = normalize_body(document.body)
    if not title:
        raise PromptFormatError(f"{document.path}: title 不能为空")
    if not body:
        raise PromptFormatError(f"{document.path}: 正文不能为空")

    tags = ", ".join(split_tags(",".join(document.tags)))
    description = _single_line(document.description)
    return (
        "---\n"
        f"title: {title}\n"
        f"tags: {tags}\n"
        f"description: {description}\n"
        "---\n\n"
        f"{body}\n"
    )


def ensure_library(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    return root


def load_library(root: Path) -> tuple[list[PromptDocument], list[str]]:
    ensure_library(root)
    prompts: list[PromptDocument] = []
    warnings: list[str] = []
    for path in sorted(root.rglob("*.md")):
        try:
            prompts.append(parse_document(path.read_text(encoding="utf-8"), path))
        except (OSError, UnicodeError, PromptFormatError) as error:
            warnings.append(str(error))
    prompts.sort(key=lambda prompt: prompt.title.casefold())
    return prompts, warnings


def normalize_body(body: str) -> str:
    return body.replace("\r\n", "\n").replace("\r", "\n").strip()


def body_digest(body: str) -> str:
    return hashlib.sha256(normalize_body(body).encode("utf-8")).hexdigest()


def find_duplicate(
    prompts: Iterable[PromptDocument],
    body: str,
) -> Path | None:
    expected = body_digest(body)
    for prompt in prompts:
        if body_digest(prompt.body) == expected:
            return prompt.path
    return None


def sanitize_filename(title: str, now: datetime | None = None) -> str:
    parts: list[str] = []
    for character in _single_line(title):
        if character.isalnum() or character in {"-", "_"}:
            parts.append(character)
        else:
            parts.append("-")
    stem = re.sub(r"-+", "-", "".join(parts)).strip("-_")
    if stem:
        return stem
    timestamp = now or datetime.now()
    return f"prompt-{timestamp:%Y%m%d-%H%M%S}"


def next_available_path(root: Path, stem: str) -> Path:
    candidate = root / f"{stem}.md"
    if not candidate.exists():
        return candidate
    suffix = 2
    while True:
        candidate = root / f"{stem}-{suffix}.md"
        if not candidate.exists():
            return candidate
        suffix += 1


def save_document(
    root: Path,
    *,
    title: str,
    tags: Sequence[str],
    description: str,
    body: str,
) -> Path:
    ensure_library(root)
    document = PromptDocument(
        path=Path("<new>"),
        title=_single_line(title),
        tags=split_tags(",".join(tags)),
        description=_single_line(description),
        body=normalize_body(body),
    )
    rendered = render_document(document)
    destination = next_available_path(root, sanitize_filename(document.title))

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=root,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary.write(rendered)
            temporary.flush()
            os.fsync(temporary.fileno())
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, destination)
    except Exception:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise
    return destination
