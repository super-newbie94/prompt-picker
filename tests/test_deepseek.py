import io
import json
import unittest
from urllib.error import HTTPError, URLError

from prompt_picker.deepseek import (
    DeepSeekError,
    PromptMetadata,
    extract_metadata,
    parse_metadata,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return json.dumps(self.payload, ensure_ascii=False).encode("utf-8")


def completion(content):
    return {
        "choices": [
            {
                "message": {
                    "content": content,
                }
            }
        ]
    }


class MetadataTests(unittest.TestCase):
    def test_parses_and_normalizes_metadata(self):
        result = parse_metadata(
            '{"title":" 代码\\n审查 ","tags":["开发","review","开发","  "],'
            '"description":"检查\\n风险"}'
        )

        self.assertEqual(
            result,
            PromptMetadata(
                title="代码 审查",
                tags=("开发", "review"),
                description="检查 风险",
            ),
        )

    def test_rejects_malformed_json(self):
        with self.assertRaises(DeepSeekError):
            parse_metadata("{")

    def test_rejects_empty_title(self):
        with self.assertRaisesRegex(DeepSeekError, "title"):
            parse_metadata('{"title":"","tags":["开发"],"description":"描述"}')

    def test_rejects_empty_description(self):
        with self.assertRaisesRegex(DeepSeekError, "description"):
            parse_metadata('{"title":"标题","tags":["开发"],"description":"  "}')

    def test_rejects_non_array_tags(self):
        with self.assertRaisesRegex(DeepSeekError, "tags"):
            parse_metadata('{"title":"标题","tags":"开发","description":"描述"}')

    def test_rejects_empty_tags(self):
        with self.assertRaisesRegex(DeepSeekError, "tags"):
            parse_metadata('{"title":"标题","tags":[],"description":"描述"}')

    def test_rejects_more_than_eight_tags(self):
        tags = [f"标签{index}" for index in range(9)]
        content = json.dumps(
            {"title": "标题", "tags": tags, "description": "描述"},
            ensure_ascii=False,
        )

        with self.assertRaisesRegex(DeepSeekError, "八"):
            parse_metadata(content)


class DeepSeekClientTests(unittest.TestCase):
    def test_sends_expected_request_and_parses_response(self):
        recorded = {}

        def opener(request, timeout):
            recorded["request"] = request
            recorded["timeout"] = timeout
            return FakeResponse(
                completion(
                    '{"title":"代码审查","tags":["开发","安全"],'
                    '"description":"检查风险"}'
                )
            )

        result = extract_metadata(
            "这是原始提示词",
            "test-key",
            opener=opener,
            timeout=12.5,
        )

        request = recorded["request"]
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(request.full_url, "https://api.deepseek.com/chat/completions")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-key")
        self.assertEqual(request.get_header("Content-type"), "application/json")
        self.assertEqual(recorded["timeout"], 12.5)
        self.assertEqual(payload["model"], "deepseek-v4-flash")
        self.assertEqual(payload["thinking"], {"type": "disabled"})
        self.assertEqual(payload["response_format"], {"type": "json_object"})
        self.assertIn("这是原始提示词", payload["messages"][1]["content"])
        self.assertEqual(result.title, "代码审查")

    def test_retries_invalid_response_once(self):
        responses = iter(
            [
                FakeResponse(completion("{")),
                FakeResponse(
                    completion(
                        '{"title":"标题","tags":["标签"],"description":"描述"}'
                    )
                ),
            ]
        )
        calls = 0

        def opener(request, timeout):
            nonlocal calls
            calls += 1
            return next(responses)

        result = extract_metadata("正文", "key", opener=opener)

        self.assertEqual(result.title, "标题")
        self.assertEqual(calls, 2)

    def test_rejects_invalid_response_after_retry(self):
        calls = 0

        def opener(request, timeout):
            nonlocal calls
            calls += 1
            return FakeResponse(completion("{}"))

        with self.assertRaisesRegex(DeepSeekError, "格式"):
            extract_metadata("正文", "key", opener=opener)

        self.assertEqual(calls, 2)

    def test_maps_http_statuses_to_safe_messages(self):
        cases = (
            (401, "认证失败"),
            (429, "请求过于频繁"),
            (500, "服务暂时不可用"),
        )
        for status, expected in cases:
            with self.subTest(status=status):
                def opener(request, timeout, status=status):
                    raise HTTPError(
                        request.full_url,
                        status,
                        "raw server error",
                        hdrs=None,
                        fp=io.BytesIO(),
                    )

                with self.assertRaisesRegex(DeepSeekError, expected):
                    extract_metadata("敏感正文", "secret-key", opener=opener)

    def test_closes_http_error_response(self):
        class TrackingHTTPError(HTTPError):
            was_closed = False

            def close(self):
                self.was_closed = True
                return super().close()

        error = TrackingHTTPError(
            "https://api.deepseek.com/chat/completions",
            401,
            "unauthorized",
            hdrs=None,
            fp=None,
        )

        def opener(request, timeout):
            raise error

        with self.assertRaises(DeepSeekError):
            extract_metadata("正文", "key", opener=opener)

        self.assertTrue(error.was_closed)

    def test_maps_network_error_without_leaking_secret_or_body(self):
        def opener(request, timeout):
            raise URLError("network down")

        with self.assertRaises(DeepSeekError) as raised:
            extract_metadata("绝不能泄露的正文", "secret-key", opener=opener)

        message = str(raised.exception)
        self.assertIn("网络", message)
        self.assertNotIn("secret-key", message)
        self.assertNotIn("绝不能泄露的正文", message)

    def test_maps_timeout_to_safe_error(self):
        def opener(request, timeout):
            raise TimeoutError("slow")

        with self.assertRaisesRegex(DeepSeekError, "超时"):
            extract_metadata("正文", "key", opener=opener)


if __name__ == "__main__":
    unittest.main()
