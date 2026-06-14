# c_to_rust_harness

A lightweight **Skills + Tools** harness for AI-agent-driven C++→Rust rewriting.

## Philosophy

**Python tools do what agents cannot** — filesystem scanning, regex analysis, shell commands and JSON I/O.
**AI agents do what Python should not** — read translation templates, generate Rust code, make design decisions.

The skill directory (`skill/`) contains the knowledge an agent needs to translate C++ patterns to Rust idioms.
The CLI tools (`c2r`) provide deterministic analysis and verification.

## Structure

```
c_to_rust_harness/
├── pyproject.toml          # pip install -e .     → c2r CLI
├── c2r.yaml                # default project config
├── demo.sh                 # end-to-end demo
├── skill/
│   ├── SKILL.md            # agent entry point — tells the LLM how to use this harness
│   └── references/         # translation knowledge base
│       ├── rosetta.md      # C++ → Rust type/idiom mapping
│       ├── patterns.md     # when to apply each pattern
│       ├── traps.md        # common pitfalls
│       ├── lessons.md      # historical failures & fixes
│       └── templates/       # prompt templates (agent reads, not rendered)
├── src/
│   └── cpp_to_rust/        # c2r Python package
│       ├── cli.py          # 3 commands: analyze, verify, self-repair
│       ├── analyzer.py     # C++ scanner with 7 built-in patterns
│       └── self_repair.py  # diagnose → repair → record lesson
└── tests/
    ├── fixtures/
    │   └── sample-cpp-project/
    └── test_*.py
```

## Quick Start

```bash
# Install CLI tools
pip install -e .

# Analyze a C++ project
c2r analyze path/to/cpp-project -o analysis.json

# Verify a Rust project
c2r verify path/to/rust-project -o report.json

# Self-repair: diagnose failure, patch template, record lesson
c2r self-repair --report report.json --skill-dir skill/ --lessons lessons.md
```

## 3 Commands Only

| Command | What it does |
|---|---|
| `c2r analyze` | Scan C++ files, extract classes, match 7 rewriting patterns |
| `c2r verify` | Run `cargo check` and produce structured report |
| `c2r self-repair` | Diagnose → patch template → record lesson in one step |

## Built-in Patterns

- **virtual_base_class** — Virtual base class → Rust trait
- **tagged_union** — C union → Rust enum
- **factory_switch** — Switch-based factory → enum dispatch
- **refcount_lifecycle** — Manual refcount → `Arc<T>`
- **lockfree_cas** — CAS/atomics → `AtomicPtr` / `AtomicBool`
- **platform_ifdef** — `#ifdef` → `#[cfg]`
- **errno_error** — errno returns → `Result<T, E>`

## Skill for AI Agents

When working with an AI agent that supports skill files, point it to `skill/SKILL.md` — it contains the full workflow definition and instructions.

## License

MIT
