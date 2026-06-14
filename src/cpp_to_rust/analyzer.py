"""C++ project analyzer with built-in patterns."""

import json
import re
from pathlib import Path
from typing import Any

PATTERNS: dict[str, dict[str, str]] = {
    "virtual_base_class": {
        "name": "Virtual Base Class → Trait",
        "regex": r"class\s+\w+\s*\{[^}]*virtual\s+~\w+",
        "skill_template": "trait_from_class.txt",
    },
    "tagged_union": {
        "name": "Tagged Union → Rust Enum",
        "regex": r"enum\s+\w+\s*\{[^}]*\}\s*\w+;\s*union",
        "skill_template": "union_to_enum.txt",
    },
    "factory_switch": {
        "name": "Factory Switch → Enum Dispatch",
        "regex": r"switch\s*\(\s*\w+\s*\)\s*\{[^}]*case\s+\w+:\s*new",
        "skill_template": "factory_to_enum.txt",
    },
    "refcount_lifecycle": {
        "name": "Reference Count Lifecycle → Arc<T>",
        "regex": r"(atomic_counter_t|_term_acks|launch_child|process_term_req)",
        "skill_template": "trait_from_class.txt",
    },
    "lockfree_cas": {
        "name": "Lock-Free CAS Protocol → AtomicPtr",
        "regex": r"(atomic_cas|atomic_ptr_t|compare_exchange|InterlockedCompareExchange)",
        "skill_template": "lockfree_queue.txt",
    },
    "platform_ifdef": {
        "name": "Platform #ifdef → #[cfg]",
        "regex": r"#if\s+defined\s*\(\s*\w+",
        "skill_template": "ifdef_to_cfg.txt",
    },
    "errno_error": {
        "name": "errno Error Codes → Result<T, E>",
        "regex": r"(return\s+-1;\s*$|errno\s*=\s*E\w+)",
        "skill_template": "trait_from_class.txt",
    },
}


def _extract_includes(text: str) -> list[str]:
    return re.compile(r'#include\s+"([^"]+)"').findall(text)


def _extract_classes(text: str) -> dict[str, dict[str, Any]]:
    classes: dict[str, dict[str, Any]] = {}
    class_re = re.compile(
        r"class\s+(\w+)\s*(?::\s*(?:public|protected|private)\s+(\w+))?\s*\{",
        re.MULTILINE,
    )
    for m in class_re.finditer(text):
        name = m.group(1)
        base = m.group(2)
        classes[name] = {"base": base, "kind": "base" if not base else "derived"}
    return classes


def _match_patterns(
    text: str, patterns: dict[str, dict[str, str]]
) -> dict[str, list[dict[str, Any]]]:
    matches: dict[str, list[dict[str, Any]]] = {}
    for pid, pdef in patterns.items():
        rx = re.compile(pdef["regex"], re.MULTILINE)
        found = [
            {"start": m.start(), "end": m.end(), "match": m.group(0)}
            for m in rx.finditer(text)
        ]
        if found:
            matches[pid] = found
    return matches


def analyze_project(project_path: str) -> dict[str, Any]:
    """Scan a C++ project directory and return structured analysis."""
    root = Path(project_path)
    all_sources = [f for f in root.rglob("*") if f.suffix in {".cpp", ".cc", ".cxx", ".hpp", ".h"}]

    dependency_graph: dict[str, list[str]] = {}
    class_hierarchy: dict[str, dict[str, Any]] = {}
    pattern_matches: dict[str, list[str]] = {pid: [] for pid in PATTERNS}
    total_lines = 0

    for source in all_sources:
        rel = source.relative_to(root).as_posix()
        text = source.read_text(encoding="utf-8", errors="ignore")
        total_lines += len(text.splitlines())

        dependency_graph[rel] = _extract_includes(text)

        for name, info in _extract_classes(text).items():
            class_hierarchy[name] = {**info, "file": rel}

        for pid, ms in _match_patterns(text, PATTERNS).items():
            pattern_matches[pid].extend(f"{rel}:{m['start']}" for m in ms)

    return {
        "summary": {
            "files": len(dependency_graph),
            "lines": total_lines,
        },
        "class_hierarchy": class_hierarchy,
        "dependency_graph": dependency_graph,
        "pattern_matches": pattern_matches,
    }


def write_analysis(project_path: str, output_path: str) -> None:
    result = analyze_project(project_path)
    Path(output_path).write_text(json.dumps(result, indent=2), encoding="utf-8")
