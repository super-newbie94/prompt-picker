from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


API_URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-v4-flash"


class DeepSeekError(RuntimeError):
    pass


class _InvalidResponse(DeepSeekError):
    pass


@dataclass(frozen=True)
class PromptMetadata:
    title: str
    tags: tuple[str, ...]
    description: str


def _single_line(value: str) -> str:
    return " ".join(value.split())


def parse_metadata(content: str) -> PromptMetadata:
    try:
        value = json.loads(content)
    except (json.JSONDecodeError, TypeError) as error:
        raise _InvalidResponse("DeepSeek 返回的 JSON 无效") from error
    if not isinstance(value, dict):
        raise _InvalidResponse("DeepSeek 返回的 JSON 必须是对象")

    raw_title = value.get("title")
    if not isinstance(raw_title, str) or not _single_line(raw_title):
        raise _InvalidResponse("DeepSeek 返回的 title 不能为空")
    title = _single_line(raw_title)

    raw_description = value.get("description")
    if (
        not isinstance(raw_description, str)
        or not _single_line(raw_description)
    ):
        raise _InvalidResponse("DeepSeek 返回的 description 不能为空")
    description = _single_line(raw_description)

    raw_tags = value.get("tags")
    if not isinstance(raw_tags, list) or any(
        not isinstance(tag, str) for tag in raw_tags
    ):
        raise _InvalidResponse("DeepSeek 返回的 tags 必须是字符串数组")
    tags: list[str] = []
    seen: set[str] = set()
    for raw_tag in raw_tags:
        tag = _single_line(raw_tag)
        if tag and tag not in seen:
            seen.add(tag)
            tags.append(tag)
    if not tags:
        raise _InvalidResponse("DeepSeek 返回的 tags 不能为空")
    if len(tags) > 8:
        raise _InvalidResponse("DeepSeek 返回的 tags 不能超过八项")

    return PromptMetadata(
        title=title,
        tags=tuple(tags),
        description=description,
    )


def _request(body: str, api_key: str) -> Request:
    system_prompt = (
        "你负责从一条完整提示词中提炼检索元数据，不得改写提示词正文。"
        "请只输出 JSON 对象，不要输出 Markdown 或解释。"
        "JSON 格式示例："
        '{"title":"代码审查","tags":["开发","review","安全"],'
        '"description":"检查代码质量、潜在缺陷和安全风险"}。'
        "title 和 description 必须是简洁的单行中文；"
        "tags 必须包含一至八个适合检索的中文或英文短词。"
    )
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": body},
        ],
        "response_format": {"type": "json_object"},
        "thinking": {"type": "disabled"},
        "max_tokens": 512,
        "stream": False,
    }
    return Request(
        API_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )


def _response_content(response_body: bytes) -> str:
    try:
        payload = json.loads(response_body.decode("utf-8"))
        content = payload["choices"][0]["message"]["content"]
    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
        KeyError,
        IndexError,
        TypeError,
    ) as error:
        raise _InvalidResponse("DeepSeek 响应结构无效") from error
    if not isinstance(content, str):
        raise _InvalidResponse("DeepSeek 响应内容无效")
    return content


def _http_error(status: int) -> DeepSeekError:
    if status in {401, 403}:
        return DeepSeekError("DeepSeek API 认证失败，请检查 DEEPSEEK_API_KEY")
    if status == 429:
        return DeepSeekError("DeepSeek API 请求过于频繁或额度不足，请稍后重试")
    if status >= 500:
        return DeepSeekError("DeepSeek 服务暂时不可用，请稍后重试")
    return DeepSeekError(f"DeepSeek API 请求失败（HTTP {status}）")


def extract_metadata(
    body: str,
    api_key: str,
    *,
    opener: Callable = urlopen,
    max_parse_attempts: int = 2,
    timeout: float = 30.0,
) -> PromptMetadata:
    if not body.strip():
        raise DeepSeekError("提示词正文不能为空")
    if not api_key:
        raise DeepSeekError("缺少 DEEPSEEK_API_KEY")

    attempts = max(1, max_parse_attempts)
    last_response_error: _InvalidResponse | None = None
    for _ in range(attempts):
        request = _request(body, api_key)
        try:
            with opener(request, timeout=timeout) as response:
                response_body = response.read()
        except HTTPError as error:
            mapped_error = _http_error(error.code)
            error.close()
            raise mapped_error from error
        except TimeoutError as error:
            raise DeepSeekError("连接 DeepSeek API 超时，请稍后重试") from error
        except URLError as error:
            raise DeepSeekError("无法连接 DeepSeek API，请检查网络") from error
        except OSError as error:
            raise DeepSeekError("访问 DeepSeek API 时发生网络错误") from error

        try:
            return parse_metadata(_response_content(response_body))
        except _InvalidResponse as error:
            last_response_error = error

    raise DeepSeekError("DeepSeek 返回格式无效，请重试") from last_response_error
