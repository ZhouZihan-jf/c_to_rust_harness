# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A **Skills + Tools** harness for AI-agent-driven C++→Rust rewriting. Python CLI (`c2r`) handles deterministic tasks agents do poorly (filesystem scanning, regex analysis, `cargo` invocation, JSON I/O). AI agents handle translation decisions guided by `skill/` references and templates. The libzmq→rust-zmq translation serves as the canonical example, but the harness itself is project-agnostic.

## Competition Context

This project is a **competition entry** for evaluating code-agent-driven C++→Rust rewriting. The design doc labels P0 as "竞赛核心" (competition core). Every architectural decision is shaped by this context:

- **Judging criteria is the agent's autonomy, not the tools' completeness.** The harness is scored on whether an AI agent, armed with the skill, can complete a phased C++→Rust rewrite *without human intervention*. The success criteria in the design spec are explicit: "新 agent 加载 skill 后，能在无人工干预下完成单阶段（如 core 层）的 analyze → translate → verify → repair 循环."
- **libzmq is the benchmark target.** A real, large (270 files, ~77K LOC), behavior-critical C++ codebase. The competition evaluates whether the agent+harness can produce a *correct*, not just syntactically valid, Rust equivalent — hence the V0–V6 layered verification strategy ending in wire-compatibility tests.
- **Deliberate minimalism signals design taste.** 3 commands, 1 dependency, 3 source files. The refactor from 9→3 commands is itself a proof point: recognizing what the AI agent does better and removing it from Python. This is the opposite of a "thick" transpiler — it demonstrates understanding of the AI/工具 boundary.
- **Self-repair is the centerpiece.** The `analyze → verify → self-repair → re-verify` closed loop, with template overrides and lesson recording, is what distinguishes this from a batch transpiler. It shows the agent *learning and adapting* within a single translation session.
- **Anti-oscillation guards are for live demos.** max_iterations=5, stop-on-same-error, human-review-after-3 — these prevent the agent from looping infinitely during evaluation, which would be an immediate failure.

## Key Commands

```bash
# Install in editable mode
pip install -e .

# Run all tests
pytest tests/ -v

# Run a single test file
pytest tests/test_analyzer.py -v

# Lint
ruff check src tests

# Analyze a C++ project (produces analysis.json)
c2r analyze path/to/cpp-project -o analysis.json

# Verify a Rust project (produces report.json)
c2r verify path/to/rust-project --phase core -o report.json

# Self-repair: diagnose failures, patch templates, record lessons
c2r self-repair --report report.json --skill-dir skill/ --override-dir .c2r/templates --lessons lessons.md
```

## Architecture

**Philosophy:** Python tools do what agents cannot; AI agents do what Python should not. The CLI was deliberately simplified from 9 commands to 3 — `plan`, `translate`, `diagnose`, `repair`, `feedback`, `pattern-list`, `pattern-match` were removed because the AI agent handles those better than deterministic Python code.

### Source modules (3 files only)

- **`cli.py`** — Click entry point exposing 3 commands: `analyze`, `verify`, `self-repair`. The `verify` command is self-contained (no separate verifier module — it just wraps `cargo check` via `subprocess`).
- **`analyzer.py`** — Scans C++ source trees with regex-based pattern detection. Contains 7 hardcoded patterns (`PATTERNS` dict) — no external YAML config needed. Produces JSON with dependency graph, class hierarchy, and pattern match locations. The `analyze` CLI command does NOT accept `--config`; config is only for the project-level `c2r.yaml` used by the agent's workflow.
- **`self_repair.py`** — Three functions: `diagnose()` classifies verification failures via `_CAUSE_MAP`, `repair()` patches templates by copying from `skill_dir` to a local `override_dir` (never mutates the installed skill), `record_lesson()` appends to `lessons.md`. The `self-repair` CLI command chains all three.

### skill/ directory (agent knowledge base)

- **`SKILL.md`** — Agent entry point. Defines the 5-phase rewrite strategy (core → transport → protocol → socket → ffi), required `c2r` command calls per stage, translation workflow, and red-flag stopping conditions.
- **`references/rosetta.md`** — C++→Rust type/container/idiom mappings with side-by-side code examples.
- **`references/patterns.md`** — Catalog of 7 core patterns with when-to-apply guidance and project-specific extension format.
- **`references/traps.md`** — 15 classified pitfalls: type, ownership, concurrency, FFI, and template traps.
- **`references/templates/`** — 8 `.txt` translation templates the agent reads directly when translating. No Jinja2 rendering — the agent IS the template engine.
- **`references/lessons.md`** — Populated at runtime by `c2r self-repair`; records historical failures and fixes.

### Important design details

- **Template overrides, not mutations:** `self-repair` writes patched templates to `.c2r/templates/` (or custom `--override-dir`), preserving the original skill templates. The agent must check overrides before falling back to `skill/references/templates/`.
- **Only 1 pip dependency:** `click>=8.1`. PyYAML and Jinja2 were removed during the refactor.
- **Pattern detection is regex-only for now** — the design reserves a tree-sitter/AST upgrade path.
- **Self-repair stopping conditions:** max 5 iterations, stop on consecutive same error, require human review after 3 rounds. These are configured by the agent reading `c2r.yaml`, not enforced by the CLI.

### Project config (`c2r.yaml`)

Minimal default config at repo root. Full configs include `project.{name,cpp_root,rust_root,excludes}`, `patterns.project_specific` (path to YAML with extra detectors), and `repair.{max_iterations,stop_on_same_error,require_human_review_after}`. The config is read by the agent, not by the tools — the `analyze` command is config-free.

### Tests

3 test files matching the 3 source modules. Tests use `subprocess.run` for CLI tests (not Click's `CliRunner`) and `tmp_path` fixtures for filesystem tests. Fixture: `tests/fixtures/sample-cpp-project/` with minimal C++ headers exercising `virtual_base_class` detection.

### docs/superpowers/

Design specs and implementation plans documenting the original vision (9-command architecture), the simplification rationale, and the final implemented architecture. The refactor plan (`2026-06-13-cpp-to-rust-refactor.md`) explains why each removed command was cut.
