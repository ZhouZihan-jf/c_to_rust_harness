---
name: cpp-to-rust
description: Use when rewriting a C++ codebase in Rust with AI assistance, especially for large projects with complex patterns like virtual inheritance, tagged unions, factories, lock-free queues, or platform-specific code.
---

# cpp-to-rust

## Overview

Guide AI agents through a systematic C++→Rust rewrite using the `c2r` CLI tools. The agent makes decisions; the tools provide deterministic analysis, translation, verification, and self-repair.

## When to Use

- C++ project >1000 lines needs a Rust rewrite
- Behavior compatibility with the original is required
- The code contains virtual classes, unions, factories, CAS/atomics, or #ifdef platforms

## When NOT to Use

- Small glue code or one-off bindings (use bindgen)
- Greenfield Rust projects with no C++ predecessor

## Core Workflow

```
Analyze → Translate (AI reads template) → Verify → Self-Repair → re-Verify
```

## Rewrite Phases

Always translate in this order. Use `analysis.json` to decide which files belong to which phase.

1. **core** — Base traits, data structures, concurrency primitives (e.g. `i_engine`, `command_t`, `ypipe_t`)
2. **transport** — TCP/IPC/UDP/WebSocket transport layer (e.g. `tcp_listener_t`, `ipc_connecter_t`)
3. **protocol** — ZMTP codec and security mechanisms (e.g. `zmtp_engine_t`, `mechanism_t`)
4. **socket** — Socket types and business logic (e.g. `pair_t`, `pub_t`, `socket_base_t`)
5. **ffi** — C ABI compatibility layer (e.g. `zmq_msg_t`, `zmq_socket`, `zmq_bind`)

Never skip phases. Core types must be translated before socket types that depend on them.

## Required Tool Calls

| Stage | Command | Why |
|---|---|---|
| Analyze | `c2r analyze <project> --config c2r.yaml -o analysis.json` | Scan C++ code for classes/patterns |
| Translate | **Read `references/templates/<name>.txt`** and apply | AI agent translates directly using templates |
| Verify | `c2r verify <rust-project> --phase <phase> -o report.json` | Run cargo check/test |
| Self-Repair | `c2r self-repair --report report.json --skill-dir . --override-dir .c2r/templates --lessons lessons.md` | Diagnose → repair template → record lesson |

## How the Agent Translates

`c2r` does **not** generate Rust code. It provides analysis and verification — the agent does the translation:

1. Run `c2r analyze` to understand the codebase
2. Read the relevant template from `references/templates/<name>.txt`
3. Apply the template rules to produce Rust code
4. Run `c2r verify` to check the Rust output
5. If verification fails, run `c2r self-repair` to diagnose and patch the template
6. **Retranslate with the updated template** — `c2r self-repair` writes patches to `.c2r/templates/`, which override the skill defaults. Always check `.c2r/templates/` first before reading the original skill template.
7. Repeat until verification passes or a red flag is hit.

## Red Flags - STOP and Ask Human

- Same error appears in two consecutive repair iterations
- `c2r self-repair` reports `requires_human: true` or `not_auto_repairable`
- Translation changes the public API without explicit approval
- Verification reaches `max_iterations`

## References

- `references/rosetta.md` - C++→Rust type and idiom mapping
- `references/patterns.md` - Pattern catalog and when to apply each
- `references/templates/` - Translation prompt templates
- `references/traps.md` - Common pitfalls
- `references/lessons.md` - Historical failures and fixes
