"""商品资料目录解析与本地文档加载。

README 是样本说明，不属于待审查的商品事实，因此加载时明确排除。
"""

import re
from html import escape
from pathlib import Path

from cribagent.contracts import (
    Message,
    ModelContext,
    OmittedDocument,
    SourceDocument,
)

DEFAULT_PRODUCT_ID = "crib_001"
DEFAULT_PRODUCTS_DIR = Path(__file__).resolve().parents[2] / "fixtures" / "products"
DOCUMENT_SUFFIXES = {".md", ".txt"}
_CLOSING_DOCUMENT_TAG = re.compile(r"</\s*(?:document|documents)\s*>", re.IGNORECASE)


def resolve_product_dir(
    product: str | Path = DEFAULT_PRODUCT_ID,
    *,
    products_dir: str | Path = DEFAULT_PRODUCTS_DIR,
) -> Path:
    """将商品 ID 或目录路径解析为商品资料目录。"""
    product_path = Path(product)
    if product_path.is_dir():
        return product_path

    candidate = Path(products_dir) / product_path
    if candidate.is_dir():
        return candidate

    raise FileNotFoundError(
        f"未找到商品资料目录：{product_path}（资料根目录：{products_dir}）"
    )


def load_product_documents(
    product: str | Path = DEFAULT_PRODUCT_ID,
    *,
    products_dir: str | Path = DEFAULT_PRODUCTS_DIR,
) -> list[SourceDocument]:
    """按文件名稳定排序加载 Markdown、文本资料，并排除 README。"""
    product_dir = resolve_product_dir(product, products_dir=products_dir)
    documents: list[SourceDocument] = []

    for path in sorted(product_dir.iterdir(), key=lambda item: item.name):
        if (
            not path.is_file()
            or path.suffix.lower() not in DOCUMENT_SUFFIXES
            or path.stem.lower() == "readme"
        ):
            continue

        documents.append(
            SourceDocument(
                doc_id=path.stem,
                filename=path.name,
                content=path.read_text(encoding="utf-8"),
            )
        )

    if not documents:
        raise ValueError(f"商品资料目录中没有可用的文档：{product_dir}")

    return documents
