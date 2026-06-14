# Common Traps & Pitfalls

## Type Traps

### 1. int size mismatch
**Trap:** C++ `int` is platform-dependent (16/32/64 bit). Rust `i32` is always 32-bit.
**Fix:** Use `c_int` for FFI boundaries, or explicitly verify size assumptions.

### 2. char signedness
**Trap:** C++ `char` signedness is implementation-defined. Rust `u8`/`i8` are explicit.
**Fix:** Map `char` to `u8` for raw bytes, `c_char` for FFI, `i8` only if signedness is guaranteed.

### 3. size_t overflow
**Trap:** C++ `size_t` is unsigned; Rust `usize` is unsigned but panics on overflow in debug.
**Fix:** Use `wrapping_*` methods or `checked_*` for arithmetic that may wrap.

### 4. nullptr vs Option
**Trap:** C++ pointers can be null. Rust references cannot be null.
**Fix:** Return `Option<&T>` or `Option<Box<T>>` where C++ returns pointers that may be null.

## Ownership Traps

### 5. shared_ptr cycles
**Trap:** `Arc<T>` does not break cycles automatically (unlike GC).
**Fix:** Use `Weak<T>` for back-references, or redesign to avoid cycles.

### 6. raw pointer lifetime
**Trap:** C++ raw pointers have no explicit lifetime. Rust references have borrow-checker-enforced lifetimes.
**Fix:** Define clear ownership: who creates, who destroys, who borrows.

### 7. double-free from copy
**Trap:** C++ copy constructors may duplicate resource handles. Rust `Clone` must be explicit.
**Fix:** Implement `Clone` only when deep copy is safe. Use `Arc` for shared ownership.

## Concurrency Traps

### 8. atomic ordering mismatch
**Trap:** C++ memory orders map directly to Rust, but the default is different (C++ `seq_cst` vs Rust's explicit requirement).
**Fix:** Always specify `Ordering` explicitly; never rely on defaults.

### 9. missing Send + Sync
**Trap:** C++ types are implicitly shareable. Rust requires `Send + Sync` for cross-thread use.
**Fix:** Add `unsafe impl Send for T {}` only after verifying thread safety. Prefer composing with `Arc<Mutex<T>>`.

### 10. lock-free ABA problem
**Trap:** CAS loops in C++ may have ABA issues. Rust's `AtomicPtr` doesn't prevent ABA.
**Fix:** Use tagged pointers or epoch-based reclamation (`crossbeam::epoch`).

## FFI Traps

### 11. ABI mismatch
**Trap:** C++ name mangling and vtable layout are not C-compatible.
**Fix:** Use `extern "C"` for FFI boundaries. Never expose C++ classes across FFI.

### 12. struct padding
**Trap:** C and Rust may pad structs differently.
**Fix:** Always use `#[repr(C)]` for FFI structs. Add compile-time size assertions.

### 13. panic across FFI
**Trap:** Rust panics crossing FFI boundaries cause undefined behavior.
**Fix:** Wrap all FFI functions with `catch_unwind`. Convert panics to error codes.

## Template Traps

### 14. over-specialization
**Trap:** Creating a template for every C++ class instead of finding common patterns.
**Fix:** Templates should be generic. Project-specific variations go in `c2r.yaml`.

### 15. hardcoded names
**Trap:** Templates with `libzmq` or `zmq` hardcoded in them.
**Fix:** Use `{{ project_name }}`, `{{ TraitName }}`, `{{ EnumName }}` variables.

## Diagnosing Failures

When `c2r diagnose` finds an issue:
1. Check `root_cause_layer`: template → fix template; pattern → fix pattern; code → re-translate; environment → ask human
2. Check `lessons.md` for similar past failures
3. Apply `c2r repair` for the specific layer
4. Re-verify after repair
5. Record outcome with `c2r feedback`
