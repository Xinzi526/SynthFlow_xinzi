# SynthFlow

SynthFlow 是一个面向金融问答与数据生成场景的原型系统，围绕 `Collect -> Generate -> Evaluate` 构建数据飞轮。当前仓库已经完成 Stage 1 到 Stage 7 的渐进式主线开发，并在此基础上补充了轻量级持久化存储，具备可运行、可测试、可扩展的基本工程形态。

## 项目状态

当前版本已经支持：

* `Chat / Info / Decision` 三类核心意图
* 单轮与多轮对话
* mock 工具调用与多步 collect
* 结构化 SFT 样本生成
* rule-based 评估与 mock LLM judge
* JSONL 运行记录落盘与 session 快照持久化
* logging、error handling、unit test、integration test

当前仍属于原型系统，尚未接入真实金融 API、真实检索校验，以及更完整的数据集管理与飞轮回流能力。

## 快速开始

### 环境要求

* Python `3.9+`
* 仅使用 Python 标准库，无需安装第三方依赖

### 单轮运行

```bash
python3 main.py --query "A股今天走势如何？"
python3 main.py --query "给我一个稳健投资组合建议"
python3 main.py --query "你是谁？"
```

输出包括：

* `Intent`
* `Complexity`
* `Answer`
* `StructuredSample`
* `Evaluation`

### 多轮运行

```bash
python3 main.py
```

多轮模式支持：

* 直接连续输入问题
* `exit` 或 `quit` 退出
* `/reset` 清空当前会话上下文

示例：

```text
User> 给我一个稳健投资组合建议
User> 再保守一点
User> 另外一个问题：你是谁？
User> /reset
```

### 日志输出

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

### 运行测试

```bash
python3 -m unittest discover -s tests
```

### 持久化存储

默认情况下，系统会把每次成功运行的结果保存到 `artifacts/` 目录：

* `artifacts/runs.jsonl`：每一轮执行的完整记录
* `artifacts/sessions/<session_id>.json`：当前会话的最新快照

可以通过 `--storage-dir` 指定自定义落盘目录：

```bash
python3 main.py --query "A股今天走势如何？" --storage-dir ./demo_artifacts
```

每次运行结束后，CLI 会输出本次写入的 `runs_path` 和 `session_path`。

## 项目结构

```text
.
├── main.py
├── pipeline.py
├── intent_classifier.py
├── planner.py
├── context_manager.py
├── collector/
├── generator/
├── evaluator/
├── storage/
├── tests/
└── ARCHITECTURE.md
```

## 文档

* 系统设计文档见 `ARCHITECTURE.md`
* README 负责项目简介、运行方式和快速上手

## 适合的开源展示方式

对于公开仓库，这种文档分层是更合适的：

* `README.md`：项目价值、当前状态、运行方式、测试方式
* `ARCHITECTURE.md`：系统设计、模块职责、阶段演进、后续扩展

这样用户第一次打开仓库能快速跑起来，深入阅读的人也能找到完整设计背景。

## License

本项目使用 [MIT License](LICENSE)。
