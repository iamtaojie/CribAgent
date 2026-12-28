# CribAgent 8 周精简学习计划

目标：用 8 周完成“中文商品资料 → 固定字段提取 → 规则与语义检查 → 审查报告 → 人工审批 → 模拟草稿”的 MVP。

每周建议投入 15～20 小时。当前不要求原文证据、引用定位、政策知识库、多 Agent 或真实平台发布。

## 当前进度

已完成：

- OpenAI-compatible 模型客户端。
- 固定字段提取和有限重试。
- `confirmed / unknown / conflict` 状态校验。
- 冲突候选保留。
- 中文商品样本和 12 项离线测试。

下一步从第 2 周开始。

## 学习资料

| 资料 | 使用方式 |
| --- | --- |
| Agent 实战 V2 | 主教材，按周选读 Agent Loop、Tools、State、Evaluation、Security |
| AI Harness 手册 | 用于项目规则、测试入口、运行命令和完成条件 |
| Agent 手册 | 概念补漏，不重复通读 |
| LangChain、LangGraph 手册 | 完成手写 MVP 后再评估是否迁移 |
| RAG 手册、两个实战项目 | 作为后续扩展，不进入当前 MVP |
| Transformer、大模型与面试资料 | 最后复盘和求职强化 |
| Java 八股 | 当前不学习，除非准备 Java 岗位 |

## 周计划

| 周次 | 学习重点 | 项目交付与验收 |
| --- | --- | --- |
| 第 1 周（代码已完成） | Structured Output、JSON Schema、上下文预算、模型错误边界 | 能解释现有 `model_client.py`、`context.py`、`contracts.py`、`extraction.py` 的数据流 |
| 第 2 周 | Agent Loop、Tools、Function Calling、停止条件 | 实现工具注册表、参数校验、超时、重复调用检测和结构化错误；只注册只读工具 |
| 第 3 周 | Session、State、Checkpoint、Human-in-the-Loop、幂等 | 实现 PRD 状态机、检查点、审批版本绑定、恢复执行，以及幂等创建模拟草稿 |
| 第 4 周 | 文档预处理、表格解析、图片 OCR、冲突处理 | 支持 PDF、Excel、图片和 Markdown；解析失败进入人工核对；冲突保留全部候选 |
| 第 5 周 | 规则引擎、语义风险、结构化报告、受约束改写 | 完成规则检查、语义风险建议、中文审查报告和英文 Listing 草稿 |
| 第 6 周 | Evaluation、Tracing、Prompt Injection、错误恢复 | 建立 40 条黄金集、字段和问题分类指标、故障注入与回归测试 |
| 第 7 周 | FastAPI、PostgreSQL、Redis worker、最小前端 | 完成上传、审查、审批和模拟草稿的网页闭环 |
| 第 8 周 | 部署、运行手册、演示与复盘 | 在线跑通一条任务，提交架构图、评测报告、8～10 分钟演示和已知限制 |

## 每周节奏

- 3 小时阅读本周指定资料。
- 2 小时设计接口、状态或测试。
- 8 小时完成最小可运行代码。
- 3 小时编写测试和失败样本。
- 2 小时代码 review、修复和复盘。
- 2 小时整理学习记录与中文提交。

每次提交前回答：

1. 输入是什么，输出由什么验证？
2. 失败时状态如何变化？
3. 重试是否安全？
4. 这个决定由模型、规则还是人完成？
5. 哪些样本证明改好了，哪些样本证明没有改坏？

## 第 2 周起手任务

1. 复习当前数据流：加载文档 → 上下文预算 → 模型调用 → JSON 解析 → schema 校验。
2. 阅读 Agent Loop 和 Tools 章节。
3. 设计 `ToolRegistry`、`ToolSpec` 和 `ToolResult` 的最小接口。
4. 注册 `search_product_facts` 和 `run_rule_check` 两个只读工具。
5. 对未知工具、非法参数、超时和重复调用编写测试。

验收：工具失败返回结构化错误；不产生数据库写入、草稿创建或外部发送。
