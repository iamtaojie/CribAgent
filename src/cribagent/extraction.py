"""结构化提取服务。

处理顺序为：构建预算内上下文、调用模型、校验最终结构。
只有 JSON 解析或 schema 校验失败才消耗尝试次数。
"""

import json
from collections.abc import Sequence
from typing import Protocol

from pydantic import ValidationError

from cribagent.context import ContextBuilder
from cribagent.contracts import ExtractionResult, Message, SourceDocument


class ModelClient(Protocol):
    """抽取服务依赖的最小模型接口，便于测试时注入固定响应。"""

    def complete(self, messages: Sequence[Message]) -> str:
        """根据消息返回模型正文。"""
        ...


class ExtractionFailedError(RuntimeError):
    """模型在限定次数内未产生通过校验的提取结果。"""


class ExtractionService:
    """执行一次受预算、schema 和尝试次数约束的属性提取。"""

    def __init__(
        self,
        model_client: ModelClient,
        *,
        max_attempts: int = 2,
        max_context_chars: int | None = None,
    ) -> None:
        """注入模型客户端并保存本轮预算和最大尝试次数。"""
        if max_attempts <= 0:
            raise ValueError("max_attempts 必须是正整数")
        self.model_client = model_client
        self.max_attempts = max_attempts
        self.max_context_chars = max_context_chars

    def extract(self, documents: Sequence[SourceDocument]) -> ExtractionResult:
        """提取全部固定字段；校验失败时有限重试，传输错误直接上抛。"""
        context = ContextBuilder(
            max_context_chars=self.max_context_chars
        ).build(documents)

        last_error: Exception | None = None
        for _ in range(self.max_attempts):
            try:
                data = json.loads(self.model_client.complete(context.messages))
                return ExtractionResult.model_validate(data)
            except (json.JSONDecodeError, ValidationError) as exc:
                # 仅重试可修正的输出问题；模型网络异常不会在此吞掉。
                last_error = exc

        raise ExtractionFailedError(
            f"模型输出在 {self.max_attempts} 次尝试后仍未通过校验：{last_error}"
        ) from last_error
