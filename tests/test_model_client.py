"""OpenAI-compatible 模型客户端离线测试。"""

import httpx
import pytest

from cribagent.contracts import Message
from cribagent.model_client import (
    ModelRequestError,
    OpenAICompatibleClient,
    OpenAICompatibleConfig,
)


class FakeResponse:
    def __init__(self, status_code: int, data: object) -> None:
        self.status_code = status_code
        self.is_success = 200 <= status_code < 300
        self._data = data

    def json(self) -> object:
        return self._data


def test_config_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEEPSEEK_BASE_URL", "https://example.com")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "secret")
    monkeypatch.setenv("DEEPSEEK_MODEL_NAME", "test-model")

    config = OpenAICompatibleConfig.from_env()

    assert config.base_url == "https://example.com"
    assert config.api_key == "secret"
    assert config.model_name == "test-model"


def test_complete_sends_messages_and_returns_content(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    def fake_post(url: str, **kwargs: object) -> FakeResponse:
        captured["url"] = url
        captured.update(kwargs)
        return FakeResponse(
            200,
            {"choices": [{"message": {"content": '{"facts": []}'}}]},
        )

    monkeypatch.setattr(httpx, "post", fake_post)
    client = OpenAICompatibleClient(
        OpenAICompatibleConfig(
            base_url="https://example.com/v1/",
            api_key="secret",
            model_name="test-model",
        )
    )

    result = client.complete([Message(role="user", content="测试")])

    assert result == '{"facts": []}'
    assert captured["url"] == "https://example.com/v1/chat/completions"
    assert captured["headers"] == {"Authorization": "Bearer secret"}
    assert captured["json"] == {
        "model": "test-model",
        "messages": [{"role": "user", "content": "测试"}],
        "temperature": 0,
    }


def test_http_error_does_not_leak_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_post(*args: object, **kwargs: object) -> FakeResponse:
        return FakeResponse(401, {})

    monkeypatch.setattr(httpx, "post", fake_post)
    client = OpenAICompatibleClient(
        OpenAICompatibleConfig(
            base_url="https://example.com",
            api_key="secret",
            model_name="test-model",
        )
    )

    with pytest.raises(ModelRequestError, match="HTTP 401") as error:
        client.complete([Message(role="user", content="测试")])

    assert "secret" not in str(error.value)
