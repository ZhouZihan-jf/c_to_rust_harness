# Pattern Catalog

## Core Patterns (always loaded)

### virtual_base_class
**C++:** Virtual base class with pure virtual methods.
**Rust:** Trait with required methods.
**Template:** `trait_from_class.txt`
**When to apply:** Any class with `virtual ... = 0` methods.

### tagged_union
**C++:** enum type tag + union data.
**Rust:** Enum with variant payloads.
**Template:** `union_to_enum.txt`
**When to apply:** `enum type_t { ... }; union args_t { ... };` pattern.

### factory_switch
**C++:** Factory function with switch returning new objects.
**Rust:** match constructing enum variants.
**Template:** `factory_to_enum.txt`
**When to apply:** `switch(type) { case X: return new X_t; }` pattern.

### refcount_lifecycle
**C++:** Atomic reference counting (`atomic_counter_t`, `_term_acks`).
**Rust:** `Arc<T>` with proper Drop.
**Template:** `trait_from_class.txt`
**When to apply:** Manual reference counting patterns.

### lockfree_cas
**C++:** Lock-free CAS protocols (`atomic_cas`, `compare_exchange`).
**Rust:** `AtomicPtr<T>` with `Ordering`.
**Template:** `lockfree_queue.txt`
**When to apply:** CAS-based concurrent data structures.

### platform_ifdef
**C++:** `#ifdef` preprocessor platform switches.
**Rust:** `#[cfg(target_os = "...")]` conditional compilation.
**Template:** `ifdef_to_cfg.txt`
**When to apply:** Platform-specific code blocks.

### errno_error
**C++:** `return -1; errno = EXXX` error handling.
**Rust:** `Result<T, E>` with error propagation.
**Template:** `trait_from_class.txt`
**When to apply:** errno-based error returns.

## Project-Specific Patterns

Project patterns are loaded from `c2r.yaml` configuration. They extend core patterns with
domain-specific detectors.

Example (`libzmq.yaml`):
```yaml
detectors:
  - id: command_t_union
    pattern: "struct\\s+command_t"
  - id: socket_subclass
    pattern: "class\\s+\\w+_t\\s*:\\s*public\\s+socket_base_t"
```

## Pattern YAML Format

```yaml
id: pattern_id
name: Human-readable name
detectors:
  - kind: regex
    pattern: "regex pattern"
prompt_template: template_name.txt
verification:
  - check_id_1
  - check_id_2
```
