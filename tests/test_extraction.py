"""结构化提取、冲突保留与重试边界测试。"""

import json
from collections.abc import Sequence

import pytest

from cribagent.contracts import FactField, FactStatus, Message, SourceDocument
from cribagent.extraction import ExtractionFailedError, ExtractionService


class FakeModelClient:
    def __init__(self, responses: list[str]) -> None:
        self.responses = responses
        self.calls = 0

    def complete(self, messages: Sequence[Message]) -> str:
        self.calls += 1
        return self.responses.pop(0)


def result_json() -> str:
    return json.dumps(
        {
            "facts": [
                {"field": "dimensions", "status": "unknown"},
                {
                    "field": "material",
                    "status": "confirmed",
                    "value": "松木",
                    "raw_value": "松木",
                },
                {
                    "field": "recommended_age",
                    "status": "conflict",
                    "candidates": [
                        {"value": "0-24 个月", "raw_value": "出生至 24 个月"},
                        {"value": "0-5 岁", "raw_value": "新生儿至 5 岁"},
                    ],
                },
                {"field": "assembly_method", "status": "unknown"},
                {"field": "safety_claims", "status": "unknown"},
            ]
        },
        ensure_ascii=False,
    )


def test_extracts_facts_and_preserves_conflict() -> None:
    document = SourceDocument(
        doc_id="doc-1",
        filename="规格书.md",
        content="材质：松木。",
    )
    service = ExtractionService(FakeModelClient([result_json()]))

    result = service.extract([document])

    assert result.fact_for(FactField.MATERIAL).status is FactStatus.CONFIRMED
    age = result.fact_for(FactField.RECOMMENDED_AGE)
    assert age.status is FactStatus.CONFLICT
    assert {candidate.value for candidate in age.candidates} == {
        "0-24 个月",
        "0-5 岁",
    }


def test_retries_invalid_output_then_succeeds() -> None:
    document = SourceDocument(doc_id="doc-1", filename="规格书.md", content="材质：松木。")
    client = FakeModelClient(["不是 JSON", result_json()])
    service = ExtractionService(client, max_attempts=2)

    result = service.extract([document])

    assert client.calls == 2
    assert result.fact_for(FactField.MATERIAL).value == "松木"


def test_exhausted_retries_raise() -> None:
    document = SourceDocument(doc_id="doc-1", filename="规格书.md", content="资料")
    service = ExtractionService(FakeModelClient(["不是 JSON", "{}"]), max_attempts=2)

    with pytest.raises(ExtractionFailedError, match="2 次尝试"):
        service.extract([document])
