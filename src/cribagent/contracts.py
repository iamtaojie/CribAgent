"""CribAgent 的核心数据契约。

模型直接返回固定字段的 `ExtractionResult`；当前 MVP 不保存原文证据或偏移量。
"""

from enum import Enum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


# 去除首尾空白后仍需保留至少一个字符，避免把空字符串当成有效值。
NonEmptyText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
]


class SourceDocument(BaseModel):
    """待审查的原始文档。"""

    doc_id: NonEmptyText = Field(..., description="稳定且唯一的文档 ID")
    filename: NonEmptyText = Field(..., description="文件名")
    content: str = Field(..., description="文档完整正文")
    document_version: int = Field(default=1, ge=1, description="文档版本")


class Message(BaseModel):
    """提交给模型的一条消息。"""

    model_config = ConfigDict(extra="forbid")

    role: Literal["system", "user", "assistant", "tool"] = Field(..., description="消息角色")
    content: str = Field(..., description="消息正文")


class OmittedDocument(BaseModel):
    """因完整文档超出上下文预算而被跳过的资料及原因。"""

    model_config = ConfigDict(extra="forbid")

    doc_id: NonEmptyText = Field(..., description="未纳入上下文的文档 ID")
    reason: NonEmptyText = Field(..., description="未纳入原因")


class ModelContext(BaseModel):
    """一次模型请求的完整上下文快照。"""

    model_config = ConfigDict(extra="forbid")

    messages: list[Message] = Field(..., description="提交给模型的消息")
    included_doc_ids: list[str] = Field(..., description="完整纳入的文档 ID")
    omitted_documents: list[OmittedDocument] = Field(..., description="因预算被跳过的文档")
    context_chars: int = Field(..., ge=0, description="所有消息的总字符数")


class FactField(str, Enum):
    """MVP 固定提取的五类商品属性。"""

    DIMENSIONS = "dimensions"
    MATERIAL = "material"
    RECOMMENDED_AGE = "recommended_age"
    ASSEMBLY_METHOD = "assembly_method"
    SAFETY_CLAIMS = "safety_claims"


class FactStatus(str, Enum):
    """事实状态：已确认、未知或存在冲突。"""

    CONFIRMED = "confirmed"
    UNKNOWN = "unknown"
    CONFLICT = "conflict"


class FactCandidate(BaseModel):
    """冲突场景下的一个独立候选值。"""

    model_config = ConfigDict(extra="forbid", frozen=True)

    value: NonEmptyText = Field(..., description="规范化后的值")
    raw_value: NonEmptyText = Field(..., description="原始表达")


class ProductFact(BaseModel):
    """单个商品属性的提取结果；冲突候选不会被静默合并。"""

    model_config = ConfigDict(extra="forbid", frozen=True)

    field: FactField
    status: FactStatus
    value: NonEmptyText | None = None
    raw_value: NonEmptyText | None = None
    candidates: list[FactCandidate] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_status_shape(self) -> "ProductFact":
        """按状态校验字段组合，避免未知值被当成确认值。"""
        if self.status is FactStatus.CONFIRMED:
            if self.value is None or self.raw_value is None:
                raise ValueError("confirmed 必须同时包含 value 和 raw_value")
            if self.candidates:
                raise ValueError("confirmed 不能包含 candidates")
        elif self.status is FactStatus.UNKNOWN:
            if self.value is not None or self.raw_value is not None or self.candidates:
                raise ValueError("unknown 不能包含值或候选值")
        else:
            if self.value is not None or self.raw_value is not None:
                raise ValueError("conflict 必须把值放进 candidates")
            distinct_values = {candidate.value for candidate in self.candidates}
            if len(self.candidates) < 2 or len(distinct_values) < 2:
                raise ValueError("conflict 必须包含至少两个不同的候选值")
        return self


class ExtractionResult(BaseModel):
    """固定字段集合的最终提取结果。"""

    model_config = ConfigDict(extra="forbid", frozen=True)

    facts: list[ProductFact]

    @model_validator(mode="after")
    def validate_all_fields_once(self) -> "ExtractionResult":
        """固定字段必须完整出现且每个字段只能出现一次。"""
        fields = [fact.field for fact in self.facts]
        if len(fields) != len(set(fields)):
            raise ValueError("每个属性字段只能出现一次")
        if set(fields) != set(FactField):
            missing = ", ".join(field.value for field in FactField if field not in fields)
            raise ValueError(f"提取结果缺少字段：{missing}")
        return self

    def fact_for(self, field: FactField) -> ProductFact:
        """按字段读取单条事实，缺失时显式报错。"""
        for fact in self.facts:
            if fact.field is field:
                return fact
        raise KeyError(field)
