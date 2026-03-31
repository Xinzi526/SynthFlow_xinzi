# 📄 SynthFlow 系统设计文档（Structured for AI Coding）

## 1. 项目概述（Overview）

### 1.1 项目名称

**SynthFlow：金融领域 SFT 数据飞轮系统**

### 1.2 项目目标

构建一个自动化数据生成系统，通过“**收集（Collect）-生成（Generate）-评估（Evaluate）**”闭环流程，将用户问题转化为高质量的金融领域指令微调（SFT）训练数据。

### 1.3 核心能力

* 支持**多意图、多复杂度任务**
* 支持**多轮对话上下文演化**
* 支持**工具调用驱动的数据收集**
* 支持**结构化训练样本生成**
* 支持**多维度自动评估与反馈优化**

---

### 1.4 当前实现状态（Stage 7）

当前仓库中的实现已经完成从 Stage 1 到 Stage 7 的渐进式构建，形成了一个**可运行、可测试、可扩展**的原型系统。

#### 当前结论

* 已满足 README 中的核心闭环目标：`Collect -> Generate -> Evaluate`
* 已支持单轮与多轮对话、mock 工具调用、结构化 SFT 样本生成、自动评估、测试、日志与错误处理
* 但**尚未完全覆盖**本设计文档中面向最终形态的所有长期能力

#### 已实现能力

* `Chat / Info / Decision` 三类核心意图
* `ContextManager` 多轮上下文管理，支持 `retain / append / prune`
* `Tool.call(query, context)` 抽象接口
* `NewsTool` 与 `AssetTool` 两个 mock 工具
* 多步 collect 调用与 context 累积
* 结构化 SFT 样本输出：`instruction / input / output / meta`
* 信息型回答与投资方案型回答
* Rule-based 评估 + mock LLM judge
* CLI 单轮/多轮运行、单元测试、integration test、logging、error handling

#### 当前未完全覆盖的设计项

* `Analysis` 意图尚未独立实现，当前复杂分析请求主要被归入 `Info`
* 复杂度分级框架已保留，但当前实际输出仍以 `L1` 为主
* `Data Flywheel Storage` 尚未实现
* `Credibility / Retrieval-based` 评估尚未实现真实检索校验
* README 中提到的 `reweight`、`RAG`、实时金融 API、回测等能力仍属于后续扩展方向

---

## 2. 系统总体架构（Architecture）

```
User Query
    ↓
[Intent & Complexity Classifier]
    ↓
[Planner / Orchestrator]
    ↓
 ┌───────────────┐
 │ Collect Layer │  ← 多轮工具调用
 └───────────────┘
    ↓
 ┌───────────────┐
 │ Generate Layer│  ← SFT样本生成
 └───────────────┘
    ↓
 ┌───────────────┐
 │ Evaluate Layer│  ← 多维评估
 └───────────────┘
    ↓
[Data Flywheel Storage]
```

---

## 3. 核心模块设计

---

## 3.1 意图与复杂度建模（Intent Modeling）

### 3.1.1 意图分类

| 类型                | 描述       | 示例          |
| ----------------- | -------- | ----------- |
| **闲聊类（Chat）**     | 无需外部数据   | “你今天开心吗？”   |
| **信息查询类（Info）**   | 仅需资讯数据   | “A股今天走势如何？” |
| **分析类（Analysis）** | 需要多源信息   | “战争对市场影响？”  |
| **决策类（Decision）** | 需要投资方案生成 | “给我一个投资组合”  |

---

### 3.1.2 复杂度分级

| Level | 特征           |
| ----- | ------------ |
| L1    | 单轮、无工具       |
| L2    | 单轮、单次工具调用    |
| L3    | 多轮、少量工具调用    |
| L4    | 多轮、多工具、多步骤推理 |

---

## 3.2 Collect 模块（数据收集层）

### 3.2.1 设计目标

通过多步工具调用，构建两类核心信息：

#### （1）信息类数据（Information Data）

* 新闻（宏观、行业）
* 财报/研报
* 市场数据

#### （2）标的类数据（Asset Data）

* 股票
* ETF
* 商品/指数
* 配置候选池

---

### 3.2.2 工具抽象接口

```python
class Tool:
    def call(self, query: str, context: dict) -> dict:
        pass
```

---

### 3.2.3 多步收集机制（Multi-Step Collection）

```python
for step in plan:
    result = tool.call(step.query, context)
    context.update(result)
```

---

### 3.2.4 上下文累积策略（关键点）

支持多轮对话中的：

* **继承（retain）**
* **增量（add）**
* **裁剪（prune）**
* **重权重（reweight）**

```python
context_t = merge(context_t-1, new_info)
```

---

## 3.3 Generate 模块（生成层）

### 3.3.1 输出结构（SFT Sample Schema）

```json
{
  "instruction": "...",
  "input": {
    "context": "...",
    "collected_data": {...}
  },
  "output": "...",
  "meta": {
    "intent": "...",
    "complexity": "...",
    "tools_used": [...]
  }
}
```

---

### 3.3.2 生成类型

#### （1）信息型回答

* 总结市场
* 分析趋势

#### （2）决策型回答（重点）

必须包含：

* 投资标的（Assets）
* 权重分配（Weights）
* 理由（Rationale）
* 风险提示（Risk）

```json
{
  "portfolio": [
    {"asset": "AAPL", "weight": 0.3},
    {"asset": "Gold ETF", "weight": 0.2}
  ]
}
```

---

## 3.4 Evaluate 模块（评估层）

---

### 3.4.1 评估对象

| 层级         | 评估内容      |
| ---------- | --------- |
| Collect    | 数据是否充分、相关 |
| Generate   | 回答质量      |
| End-to-End | 是否满足用户意图  |

---

### 3.4.2 评估维度设计

#### （1）Collect 评估

* 信息相关性（Relevance）
* 信息覆盖度（Coverage）
* 数据可信度（Credibility）

---

#### （2）Generate 评估

* 正确性（Correctness）
* 逻辑一致性（Coherence）
* 信息利用率（Groundedness）
* 金融合理性（Financial Validity）

---

#### （3）投资方案专项评估（关键）

* 标的合理性（Asset Validity）
* 权重合理性（Allocation Soundness）
* 风险分散性（Diversification）
* 与上下文一致性（Context Alignment）

---

### 3.4.3 评估实现方式

#### ✔ LLM-as-a-Judge

```python
score = llm.evaluate(answer, context)
```

#### ✔ Rule-based

* 权重是否归一
* 是否包含风险提示

#### ✔ Retrieval-based

* 是否引用真实数据

---

## 3.5 多轮对话建模（Multi-turn Handling）

---

### 3.5.1 核心挑战

* 用户意图逐步演化
* 信息不应完全重置
* 需要“增量更新”

---

### 3.5.2 上下文更新机制

```python
class ContextManager:
    def update(self, prev_context, new_query):
        intent_shift = detect_shift(new_query)
        if intent_shift:
            return partial_reset(prev_context)
        return incremental_update(prev_context)
```

---

### 3.5.3 意图变化处理策略

| 类型    | 处理方式 |
| ----- | ---- |
| 补充信息  | 增量更新 |
| 改写需求  | 局部替换 |
| 完全新问题 | 重置   |

---

## 4. 数据飞轮（Data Flywheel）

```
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

---

## 5. 关键设计亮点（你这个项目的“加分点”）

### ⭐ 1. 意图驱动的数据生成策略

不同任务 → 不同数据构造方式

---

### ⭐ 2. Collect 与 Generate 解耦

类似你研究里的：
👉 “语义层 vs 实现层分离”

---

### ⭐ 3. 多步工具调用（Agent化）

支持复杂金融决策生成

---

### ⭐ 4. 多轮上下文演化建模

支持动态上下文

---

### ⭐ 5. 多层评估体系（非常关键！）

不是只评 answer，而是：

* Collect质量
* 推理过程
* 最终结果

---

## 6. 可扩展方向

* 引入 **RAG**
* 接入 **实时金融数据API**
* 强化学习（RLHF / RLAIF）
* 自动策略回测（Backtesting）

---

## 7. 运行与使用（How To Use）

### 7.1 环境要求

* Python `3.9+`
* 当前实现仅依赖 Python 标准库，不需要额外安装第三方包

---

### 7.2 单轮运行

直接执行一条查询：

```bash
python3 main.py --query "A股今天走势如何？"
python3 main.py --query "给我一个稳健投资组合建议"
python3 main.py --query "你是谁？"
```

输出内容包括：

* `Intent`
* `Complexity`
* `Answer`
* `StructuredSample`
* `Evaluation`

---

### 7.3 多轮对话运行

不传 `--query` 时，系统进入多轮交互模式：

```bash
python3 main.py
```

交互命令：

* 输入正常问题，系统会沿用当前会话上下文
* 输入 `exit` 或 `quit` 退出
* 输入 `/reset` 清空当前对话上下文

示例：

```text
User> 给我一个稳健投资组合建议
User> 再保守一点
User> 另外一个问题：你是谁？
User> /reset
```

---

### 7.4 日志输出

可以通过 `--log-level` 打开日志：

```bash
python3 main.py --query "A股今天走势如何？" --log-level INFO
python3 main.py --query "给我一个稳健投资组合建议" --log-level DEBUG
```

支持级别：

* `DEBUG`
* `INFO`
* `WARNING`
* `ERROR`
* `CRITICAL`

---

### 7.5 运行测试

执行全部单元测试与集成测试：

```bash
python3 -m unittest discover -s tests
```

当前测试覆盖包括：

* Stage 1 到 Stage 7 的核心模块行为
* collect / generate / evaluate 关键路径
* 多轮上下文 retain / prune 行为
* CLI 单轮与多轮 integration test
* logging 与 error handling 基本行为

---

### 7.6 当前项目入口

主要入口文件：

* `main.py`：CLI 启动入口
* `pipeline.py`：主流程编排
* `context_manager.py`：多轮上下文管理
* `collector/`：mock 工具调用与收集层
* `generator/`：结构化 SFT 样本生成
* `evaluator/`：评估层
* `tests/`：单元测试与集成测试
