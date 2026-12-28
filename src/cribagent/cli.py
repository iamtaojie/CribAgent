"""`cribagent-extract` 命令行入口。"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from cribagent.extraction import ExtractionFailedError, ExtractionService
from cribagent.model_client import (
    ModelRequestError,
    OpenAICompatibleClient,
    OpenAICompatibleConfig,
)
from cribagent.prompts import DEFAULT_PRODUCTS_DIR, load_product_documents


def _parser() -> argparse.ArgumentParser:
    """创建基线抽取命令的参数解析器。"""
    parser = argparse.ArgumentParser(
        prog="cribagent-extract",
        description="从商品资料中提取经过 schema 和固定字段校验的结构化属性。",
    )
    parser.add_argument(
        "product",
        nargs="?",
        default="crib_001",
        help="fixtures/products 下的商品目录名，或一个商品资料目录路径",
    )
    parser.add_argument(
        "--products-dir",
        type=Path,
        default=DEFAULT_PRODUCTS_DIR,
        help="商品资料根目录",
    )
    parser.add_argument(
        "--max-context-chars",
        type=int,
        default=None,
        help="system 与 user 消息的总字符预算；超预算文档整份跳过",
    )
    parser.add_argument(
        "--max-attempts",
        type=int,
        default=2,
        help="模型输出格式或 schema 校验失败时的总尝试次数",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="将结果 JSON 写入文件；不指定时打印到标准输出",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """读取商品资料并执行一次完整提取，返回进程退出码。"""
    args = _parser().parse_args(argv)
    try:
        documents = load_product_documents(
            args.product,
            products_dir=args.products_dir,
        )
        config = OpenAICompatibleConfig.from_env()
        service = ExtractionService(
            OpenAICompatibleClient(config),
            max_attempts=args.max_attempts,
            max_context_chars=args.max_context_chars,
        )
        result = service.extract(documents)
    except (
        # 参数、配置、网络模型和校验失败均转为稳定的命令行错误。
        FileNotFoundError,
        ValueError,
        ModelRequestError,
        ExtractionFailedError,
    ) as exc:
        print(f"提取失败：{exc}", file=sys.stderr)
        return 1

    output = result.model_dump_json(indent=2)
    if args.output is None:
        print(output)
    else:
        # 仅在请求写文件时创建父目录，标准输出模式不产生运行产物。
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
        print(f"结果已写入：{args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
