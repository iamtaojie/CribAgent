# CribAgent：婴儿床上架审查 Agent

面向跨境电商运营的上架前审查 Agent。系统读取中文商品资料和已有文案，提取固定商品属性，检查缺失信息、资料冲突和违规表达，生成审查报告与英文 Listing 草稿；运营确认后，再通过工具创建平台草稿。

项目当前已完成最小代码基线：可以构建受预算约束的模型上下文，调用 OpenAI-compatible 模型提取固定字段，并校验未知、确认和冲突状态。

## 文档

- [产品需求文档 PRD](docs/PRD.md)
- [当前执行的 8 周精简学习计划](docs/LEARNING_PLAN_8_WEEKS.md)
- [从零实现到 LangChain/LangGraph 的学习路径](docs/LEARNING_ROADMAP.md)
- [学习手册与资料链接](docs/LEARNING_GUIDE.md)

## 当前可运行能力

- 加载 `Markdown`、`TXT` 中文商品资料，并把正文放进不可信数据区。
- 按完整文档控制上下文预算；超出预算的文档整份跳过并保留原因。
- 要求模型输出 `dimensions`、`material`、`recommended_age`、`assembly_method`、`safety_claims` 五类属性。
- 用 Pydantic 校验固定 schema；非法 JSON 和状态组合错误会触发有限次数重试。
- 保留冲突候选，不用后一个值静默覆盖前一个值。
- `fixtures/products/crib_001` 提供统一的中文合成商品资料，覆盖正常字段、冲突、资料缺口和提示词注入场景。

## 运行

复制环境变量示例，并在 `.env` 中填写自己的模型配置：

```bash
cp .env.example .env
set -a
source .env
set +a
uv run cribagent-extract crib_001
```

也可以直接运行模块：

```bash
uv run python -m cribagent.cli crib_001 --max-context-chars 30000
```

普通测试不访问网络：

```bash
uv run pytest -q
```

## MVP 基线

- 类目：标准家用婴儿床，不含汽车安全座椅、游戏床、摇篮、床边床等相邻品类
- 市场与平台：Amazon US
- 输入：统一使用中文的供应商资料、产品规格表、测试或认证材料、产品图片及已有文案
- 输出：问题清单、规则结果、信息缺口、英文 Listing 草稿、人工审批和模拟草稿记录
- 操作边界：创建模拟平台草稿，不真实发布；涉及发布、覆盖和合规结论时必须有人确认

开发与演示仅使用公开资料、自造样本或已取得授权的数据，不使用前雇主的内部资料、客户信息或订单数据。
