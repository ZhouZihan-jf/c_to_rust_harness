# C++ → Rust Rosetta Stone

## Type Mapping

| C++ | Rust | Notes |
|-----|------|-------|
| `int` | `i32` | Default signed integer |
| `unsigned int` | `u32` | |
| `size_t` | `usize` | |
| `void*` | `*mut c_void` | FFI only; prefer typed pointers |
| `const char*` | `*const c_char` | FFI only; prefer `&str` or `CStr` |
| `char*` | `*mut c_char` | FFI only |
| `int64_t` | `i64` | |
| `uint64_t` | `u64` | |
| `bool` | `bool` | |
| `float` | `f32` | |
| `double` | `f64` | |

## Container Mapping

| C++ | Rust | Notes |
|-----|------|-------|
| `std::vector<T>` | `Vec<T>` | |
| `std::string` | `String` | |
| `std::map<K,V>` | `BTreeMap<K,V>` | Ordered; use `HashMap` if unordered |
| `std::set<T>` | `BTreeSet<T>` | |
| `std::unordered_map<K,V>` | `HashMap<K,V>` | |
| `std::array<T,N>` | `[T; N]` | |
| `std::unique_ptr<T>` | `Box<T>` | |
| `std::shared_ptr<T>` | `Arc<T>` | Thread-safe sharing |
| `std::weak_ptr<T>` | `Weak<T>` | |

## Idiom Mapping

### Virtual Base Class → Trait

```cpp
// C++
class i_engine {
public:
    virtual ~i_engine() {}
    virtual void plug() = 0;
    virtual int send(const char* data, size_t len) { return -1; }
};
```

```rust
// Rust
pub trait Engine {
    fn plug(&mut self);
    fn send(&mut self, data: &[u8]) -> Result<usize, Error> { Err(Error::NotSupported) }
}
```

### Tagged Union → Enum

```cpp
// C++
enum type_t { TYPE_A, TYPE_B };
union args_t { struct_a_t a; struct_b_t b; };
struct command_t { type_t type; args_t args; };
```

```rust
// Rust
pub enum Command {
    A(StructA),
    B(StructB),
}
```

### Factory Switch → Enum Dispatch

```cpp
// C++
socket_base_t* create_socket(int type) {
    switch (type) {
        case ZMQ_PAIR: return new pair_t();
        case ZMQ_PUB: return new pub_t();
        default: return nullptr;
    }
}
```

```rust
// Rust
fn create_socket(socket_type: SocketType) -> Result<Box<dyn Socket>, Error> {
    match socket_type {
        SocketType::Pair => Ok(Box::new(Pair::new())),
        SocketType::Pub => Ok(Box::new(Pub::new())),
    }
}
```

### errno → Result<T, E>

```cpp
// C++
int do_something() {
    if (fail) { errno = EINVAL; return -1; }
    return 0;
}
```

```rust
// Rust
fn do_something() -> Result<(), Error> {
    if fail { return Err(Error::InvalidArgument); }
    Ok(())
}
```

### Platform #ifdef → #[cfg]

```cpp
// C++
#ifdef _WIN32
    // Windows code
#else
    // Unix code
#endif
```

```rust
// Rust
#[cfg(target_os = "windows")]
mod platform { /* Windows */ }

#[cfg(not(target_os = "windows"))]
mod platform { /* Unix */ }
```

### CRTP State Machine → Function Pointer Struct

```cpp
// C++
template <typename T>
class encoder_base_t {
    typedef void (T::*step_t)();
    step_t state;
protected:
    void next_step(step_t next) { state = next; }
};
```

```rust
// Rust
struct Encoder {
    state: fn(&mut Encoder),
}
impl Encoder {
    fn next_step(&mut self, next: fn(&mut Encoder)) { self.state = next; }
}
```
