# SynthFlow 系统设计文档

## 1. 项目概述

### 1.1 项目名称

**SynthFlow：金融领域 SFT 数据飞轮系统**

### 1.2 项目目标

构建一个自动化数据生成系统，通过 `Collect -> Generate -> Evaluate` 闭环流程，将用户问题转化为高质量的金融领域指令微调数据。

### 1.3 核心能力

* 支持多意图、多复杂度任务
* 支持多轮对话上下文演化
* 支持工具调用驱动的数据收集
* 支持结构化训练样本生成
* 支持多维度自动评估与反馈优化

### 1.4 当前实现状态

当前仓库已经完成从 Stage 1 到 Stage 7 的渐进式构建，并补充了轻量级持久化存储，形成了一个**可运行、可测试、可扩展**的原型系统。

#### 已实现能力

* `Chat / Info / Decision` 三类核心意图
* `ContextManager` 多轮上下文管理，支持 `retain / append / prune`
* `Tool.call(query, context)` 抽象接口
* `NewsTool` 与 `AssetTool` 两个 mock 工具
* 多步 collect 调用与 context 累积
* 结构化 SFT 样本输出：`instruction / input / output / meta`
* 信息型回答与投资方案型回答
* Rule-based 评估 + mock LLM judge
* `JSONLStorage` 持久化运行记录与 session 快照
* CLI 单轮/多轮运行、单元测试、integration test、logging、error handling

#### 尚未完全覆盖的设计项

* `Analysis` 意图尚未独立实现，当前复杂分析请求主要被归入 `Info`
* 复杂度分级框架已保留，但当前实际输出仍以 `L1` 为主
* 仅实现了轻量级 JSONL artifact 持久化，尚未形成可检索、可筛选的数据集存储层
* `Credibility / Retrieval-based` 评估尚未实现真实检索校验
* `RAG`、实时金融 API、回测等能力仍属于后续扩展方向

## 2. 总体架构

```text
User Query
    ↓
[Intent & Complexity Classifier]
    ↓
[Planner / Orchestrator]
    ↓
 ┌───────────────┐
 │ Collect Layer │
 └───────────────┘
    ↓
 ┌───────────────┐
 │ Generate Layer│
 └───────────────┘
    ↓
 ┌───────────────┐
 │ Evaluate Layer│
 └───────────────┘
    ↓
[Data Flywheel Storage]
```

## 3. 核心模块设计

### 3.1 意图与复杂度建模

#### 意图分类

| 类型 | 描述 | 示例 |
| --- | --- | --- |
| Chat | 无需外部数据 | “你是谁？” |
| Info | 以信息总结为主 | “A股今天走势如何？” |
| Analysis | 需要更复杂的多源分析 | “战争对市场影响？” |
| Decision | 需要投资方案生成 | “给我一个投资组合” |

#### 复杂度分级

| Level | 特征 |
| --- | --- |
| L1 | 单轮、无工具 |
| L2 | 单轮、单次工具调用 |
| L3 | 多轮、少量工具调用 |
| L4 | 多轮、多工具、多步骤推理 |

### 3.2 Collect 层

#### 设计目标

通过多步工具调用构建两类核心信息：

* 信息类数据：新闻、行业、市场摘要
* 标的类数据：股票、ETF、商品、组合候选池

#### 工具抽象接口

```python
class Tool:
    def call(self, query: str, context: dict) -> dict:
        pass
```

#### 多步收集机制

```python
for step in plan:
    result = tool.call(step.query, context)
    context.update(result)
```

#### 上下文累积策略

支持多轮对话中的：

* 继承 `retain`
* 增量 `append`
* 裁剪 `prune`
* 重权重 `reweight`

### 3.3 Generate 层

#### SFT Sample Schema

```json
{
  "instruction": "...",
  "input": {
    "context": "...",
    "collected_data": {}
  },
  "output": "...",
  "meta": {
    "intent": "...",
    "complexity": "...",
    "tools_used": []
  }
}
```

#### 生成类型

1. 信息型回答
2. 决策型回答

决策型回答必须包含：

* 标的 `assets`
* 权重 `weights`
* 理由 `rationale`
* 风险提示 `risk_warning`

### 3.4 Evaluate 层

#### 评估对象

| 层级 | 评估内容 |
| --- | --- |
| Collect | 数据是否充分、相关 |
| Generate | 回答质量 |
| End-to-End | 是否满足用户意图 |

#### 评估实现方式

* Rule-based：权重是否归一、是否包含风险提示等
* LLM-as-a-Judge：当前以 mock judge 形式预留
* Retrieval-based：当前为后续扩展项

### 3.5 多轮对话建模

#### 核心挑战

* 用户意图逐步演化
* 信息不应完全重置
* 需要增量更新和必要裁剪

#### 上下文更新机制

```python
class ContextManager:
    def update(self, prev_context, new_query):
        intent_shift = detect_shift(new_query)
        if intent_shift:
            return partial_reset(prev_context)
        return incremental_update(prev_context)
```

## 4. 数据飞轮

```text
Generated Data
    ↓
Evaluation Scores
    ↓
High-quality Filtering
    ↓
Fine-tuning Dataset
    ↓
Model Improvement
    ↓
Better Generation
    ↓
(循环)
```

## 5. 当前目录映射

* `main.py`：CLI 入口
* `pipeline.py`：主流程编排
* `intent_classifier.py`：意图分类
* `planner.py`：执行计划生成
* `context_manager.py`：多轮上下文管理
* `collector/`：mock 工具与 collect 流程
* `generator/`：结构化样本生成
* `evaluator/`：评估层
* `storage/`：JSONL 持久化实现
* `tests/`：单元测试与集成测试

## 6. 后续演进建议

* 独立实现 `Analysis` 意图
* 落实 `L2-L4` 复杂度分级
* 增加真实检索校验与可信度评估
* 引入真实金融数据源与 RAG
* 增加数据存储、筛选和飞轮回流机制
