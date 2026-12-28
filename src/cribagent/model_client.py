"""OpenAI-compatible 模型客户端。

客户端只负责一次 HTTP 请求与响应提取；重试次数由 `ExtractionService`
统一控制，避免两层自动重试叠加。
"""

import os
from collections.abc import Sequence
from dataclasses import dataclass

import httpx

from cribagent.contracts import Message


class ModelRequestError(RuntimeError):
    """模型请求或响应不符合预期。"""


@dataclass(frozen=True, slots=True)
class OpenAICompatibleConfig:
    """从环境变量读取的模型连接配置。"""

    base_url: str
    api_key: str
    model_name: str

    @classmethod
    def from_env(cls) -> "OpenAICompatibleConfig":
        """读取必填环境变量；报错时只暴露缺失的变量名。"""
        names = (
            "DEEPSEEK_BASE_URL",
            "DEEPSEEK_API_KEY",
            "DEEPSEEK_MODEL_NAME",
        )
        values = {name: os.getenv(name, "").strip() for name in names}
        missing = [name for name, value in values.items() if not value]
        if missing:
            raise ValueError(f"缺少模型配置：{', '.join(missing)}")
        return cls(
            base_url=values["DEEPSEEK_BASE_URL"],
            api_key=values["DEEPSEEK_API_KEY"],
            model_name=values["DEEPSEEK_MODEL_NAME"],
        )


class OpenAICompatibleClient:
    """发送聊天补全请求并返回第一条消息正文。"""

    def __init__(
        self,
        config: OpenAICompatibleConfig,
        *,
        timeout_seconds: float = 60.0,
    ) -> None:
        """保存配置与单次请求超时时间。"""
        self.config = config
        self.timeout_seconds = timeout_seconds

    def complete(self, messages: Sequence[Message]) -> str:
        """完成一次非流式模型调用，不在此层自动重试。"""
        try:
            response = httpx.post(
                f"{self.config.base_url.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {self.config.api_key}"},
                json={
                    "model": self.config.model_name,
                    "messages": [
                        {"role": message.role, "content": message.content}
                        for message in messages
                    ],
                    "temperature": 0,
                },
                timeout=self.timeout_seconds,
            )
        except httpx.TimeoutException as exc:
            # 底层异常可能携带请求信息，这里只向上返回稳定的业务错误。
            raise ModelRequestError("模型请求超时") from exc
        except httpx.HTTPError as exc:
            raise ModelRequestError(f"模型请求失败：{type(exc).__name__}") from exc

        if not response.is_success:
            # 不记录请求头和响应正文，防止 API Key 或敏感上下文进入日志。
            raise ModelRequestError(f"模型请求失败：HTTP {response.status_code}")

        try:
            content = response.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ModelRequestError("模型响应格式无效") from exc

        if not isinstance(content, str) or not content.strip():
            raise ModelRequestError("模型响应内容为空")
        return content
