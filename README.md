# c_to_rust_harness

**Skills + Tools** —— 一套轻量级的 AI Agent 驱动的 C++→Rust 系统重写工具集。

本项目是「AI Code Agent 能力评估竞赛」的参赛作品，考察目标是：**一个加载了 skill 的 AI agent，能否在无人工干预的情况下，完成真实 C++ 项目的分阶段翻译、验证与自修复闭环。**

> 竞赛基准项目：libzmq（270 文件，~77000 行 C++ 代码）→ rust-zmq。

---

## 设计哲学

```
Python 工具只做 agent 做不好的事 —— 文件扫描、正则匹配、cargo 调用、JSON I/O。
AI agent 做 Python 不该做的事 —— 读翻译模板、生成 Rust 代码、做设计决策。
```

这是一条刻意划清的边界。CLI 不是转译器（transpiler），它是 agent 的**确定性能力底座**。翻译知识全部存放在 `skill/` 目录中，由 agent 自己读取、理解、应用。模板不经过 Jinja2 渲染——agent 本身就是模板引擎。

这带来了一个反直觉的简化：CLI 从最初设计的 9 个命令砍到 3 个。`plan`、`translate`、`diagnose`、`repair`、`pattern-list`、`pattern-match` 全部删除——因为它们本质上就是 agent 的决策和阅读理解任务，用 Python 实现反而更脆弱。

---

## 架构总览

```
┌──────────────────────────────────────────────┐
│            AI Agent (Claude / 其他)            │
│              加载 skill/SKILL.md              │
│    ┌─────────────────────────────────────┐    │
│    │  决策：选 pattern、读模板、写代码    │    │
│    │  判断：验证失败归因、何时停止自修复  │    │
│    └──────────────┬──────────────────────┘    │
└───────────────────┼──────────────────────────┘
                    │ 调用 c2r 命令
                    ▼
┌──────────────────────────────────────────────┐
│              c2r CLI (Python)                 │
│  ┌─────────┐  ┌─────────┐  ┌──────────────┐  │
│  │ analyze │  │ verify  │  │ self-repair  │  │
│  │ C++扫描 │  │cargo检查│  │诊断→修补→记录│  │
│  └────┬────┘  └────┬────┘  └──────┬───────┘  │
└───────┼────────────┼──────────────┼──────────┘
        │            │              │
        ▼            ▼              ▼
┌──────────────────────────────────────────────┐
│              知识库 (skill/references/)        │
│  rosetta.md  patterns.md  traps.md           │
│  templates/  lessons.md                      │
└──────────────────────────────────────────────┘
```

---

## 快速开始

```bash
# 安装 CLI
pip install -e .

# 扫描 C++ 项目 → 结构化分析
c2r analyze path/to/cpp-project -o analysis.json

# 验证 Rust 项目 → 结构化报告
c2r verify path/to/rust-project --phase core -o report.json

# 自修复：诊断失败 → 修补模板 → 记录教训（一步完成）
c2r self-repair --report report.json --skill-dir skill/ \
    --override-dir .c2r/templates --lessons lessons.md
```

---

## 三个命令

| 命令 | 职责 | 为什么 agent 自己做不了 |
| --- | --- | --- |
| `c2r analyze` | 扫描 C++ 源码，提取类层次、依赖图、7 种 pattern 命中 | 大规模文件系统扫描、正则匹配、输出确定性 JSON |
| `c2r verify` | 运行 `cargo check`，输出结构化报告 | 调 shell、捕获退出码和 stderr、超时控制 |
| `c2r self-repair` | 诊断验证失败 → 修补模板（写入本地覆盖目录）→ 追加 lessons.md | 精确的文件读写、模板覆盖管理、不污染 skill 安装目录 |

`self-repair` 是三个功能的合一：`diagnose` + `repair` + `feedback`。agent 通常在验证失败后连续调用它们，一个命令比三个更方便，也避免了中间状态管理的复杂性。

---

## 内置的 7 种 Pattern

`analyzer.py` 内置了 7 种正则 pattern，用于识别 C++ 代码中需要翻译的模式：

| Pattern | C++ 特征 | Rust 目标 | 模板文件 |
| --- | --- | --- | --- |
| `virtual_base_class` | `virtual ~T()` 虚析构 | `trait T` | `trait_from_class.txt` |
| `tagged_union` | `enum type_t` + `union` | `enum` with payload | `union_to_enum.txt` |
| `factory_switch` | `switch(type) { case X: return new X_t; }` | `match` + 构造 | `factory_to_enum.txt` |
| `refcount_lifecycle` | `atomic_counter_t` 手动引用计数 | `Arc<T>` | `trait_from_class.txt` |
| `lockfree_cas` | `compare_exchange` / `InterlockedCompareExchange` | `AtomicPtr` + `Ordering` | `lockfree_queue.txt` |
| `platform_ifdef` | `#if defined(_WIN32)` | `#[cfg(target_os)]` | `ifdef_to_cfg.txt` |
| `errno_error` | `return -1; errno = EXXX` | `Result<T, E>` | `trait_from_class.txt` |

---

## Agent 翻译工作流

SKILL.md 定义了完整的 5 阶段翻译策略和 agent 执行循环：

```text
Phase 0:  core      — 基础 trait、数据结构、并发原语
Phase 1:  transport — TCP/IPC/UDP/WebSocket 传输层
Phase 2:  protocol  — ZMTP 编解码与安全机制
Phase 3:  socket    — Socket 类型与业务逻辑
Phase 4:  ffi       — C ABI 兼容层
```

每个 phase 内的循环：

```
Analyze → Translate（agent 读模板）→ Verify → Self-Repair → re-Verify
   ↑                                                              │
   └──────────────── 修补模板后重新翻译 ←──────────────────────────┘
```

### Agent 的职责（写在 SKILL.md 中）

1. 调用 `c2r analyze` 理解代码库
2. 读取对应模板 `skill/references/templates/<name>.txt`
3. 根据模板规则生成 Rust 代码
4. 调用 `c2r verify` 检查 Rust 输出
5. 验证失败时调用 `c2r self-repair`
6. **检查 `.c2r/templates/` 覆盖目录**，再用原模板重新翻译
7. 重复直到通过或触发停止条件

---

## 自修复闭环

这是本 harness 的核心创新点。它不是"翻译完就完了"，而是在失败后能够：

```
verify 报告 → diagnose 分类根因 → repair 修补模板 → record 记录教训
                  │                      │                  │
                  ▼                      ▼                  ▼
            模板缺陷？pattern 误识别？   复制原模板到       追加到
            环境错误？单次翻译错误？     .c2r/templates/    lessons.md
                                      追加 CORRECTIVE NOTE
```

### 关键设计

- **模板覆盖，而非变异**：`self-repair` 将修补后的模板写入 `.c2r/templates/`（或自定义 `--override-dir`），**不动** `skill/` 中的原始模板。agent 必须先检查覆盖目录。
- **防震荡**：最多 5 轮迭代、连续相同错误停止、3 轮后需人工确认。这些由 agent 在 `c2r.yaml` 中读取。
- **失败分层**：每一类失败映射到特定的修复动作——模板缺陷→更新模板、pattern 误识别→更新 pattern、环境错误→报告用户。

### 失败分类与修复策略

| 失败类别 | 诊断特征 | 修复动作 |
| --- | --- | --- |
| 模板缺陷 | 同类文件反复相同错误 | 更新模板 |
| Pattern 误识别 | 检测与实际不符 | 更新 pattern |
| 项目规则缺失 | 仅该项目出现 | 更新 project patterns |
| 单次翻译错误 | 仅特定文件错 | 重翻译该文件 |
| 语义理解错误 | 行为测试失败 | 更新 traps.md + 重翻译 |
| 工具/环境错误 | 非翻译问题 | 报告用户 |

---

## 项目结构

```
c_to_rust_harness/
├── pyproject.toml              # pip install -e .  → c2r CLI
├── c2r.yaml                    # 项目配置（agent 读取，非工具读取）
├── demo.sh                     # 端到端演示脚本
├── skill/
│   ├── SKILL.md                # Agent 入口 → 告诉 LLM 如何使用本 harness
│   └── references/             # 翻译知识库
│       ├── rosetta.md          # C++ → Rust 类型/惯用法对照
│       ├── patterns.md         # Pattern 目录与适用条件
│       ├── traps.md            # 15 种常见陷阱
│       ├── lessons.md          # 历史失败与修复（self-repair 自动填充）
│       └── templates/          # 翻译模板（agent 直接读取）
│           ├── trait_from_class.txt
│           ├── union_to_enum.txt
│           ├── factory_to_enum.txt
│           ├── lockfree_queue.txt
│           ├── ifdef_to_cfg.txt
│           └── crtp_to_fnptr.txt
├── src/
│   └── cpp_to_rust/            # c2r Python 包（仅 3 个模块）
│       ├── cli.py              # Click 入口：analyze / verify / self-repair
│       ├── analyzer.py         # C++ 扫描器，内置 7 种 pattern
│       └── self_repair.py      # diagnose → repair → record_lesson
└── tests/
    ├── test_cli.py
    ├── test_analyzer.py
    ├── test_self_repair.py
    └── fixtures/
        └── sample-cpp-project/
```

---

## 技术栈

| 项 | 选择 |
|---|---|
| 语言 | Python 3.11+ |
| CLI 框架 | Click 8.1 |
| 依赖数量 | **1**（仅 click） |
| 测试 | pytest |
| 代码检查 | ruff |
| Pattern 检测 | 正则（预留 tree-sitter 升级路径） |
| 模板渲染 | 无——AI agent 直接读取 markdown/txt 模板 |

---

## 测试

```bash
# 运行全部测试
pytest tests/ -v

# 单独运行
pytest tests/test_analyzer.py -v
pytest tests/test_cli.py -v
pytest tests/test_self_repair.py -v

# 代码检查
ruff check src tests
```

---

## 竞赛背景

本项目是 AI Code Agent 能力评估竞赛的参赛作品。以下几项设计选择均与此背景直接相关：

- **评价标准是 agent 的自主性，不是工具的完备性。** 设计成功标准明确："新 agent 加载 skill 后，能在无人工干预下完成单阶段的 analyze → translate → verify → repair 循环"。
- **极简即品味。** 3 个命令、1 个依赖、3 个源文件。从 9→3 的简化本身就是证明点：识别出 agent 更擅长的事情并果断从 Python 中移除。
- **自修复是核心亮点。** `analyze → verify → self-repair → 重新翻译` 的闭环展示了 agent 在一次翻译会话中"学习并适应"的能力。
- **防震荡是在保护演示。** max_iterations=5、同错停止、3 轮人工确认——避免 agent 在评委面前死循环。

---

## License

MIT
