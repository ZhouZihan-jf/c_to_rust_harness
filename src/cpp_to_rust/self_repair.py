"""Self-repair loop: diagnose → repair → record lesson."""

from datetime import datetime
from pathlib import Path
from typing import Any

_CAUSE_MAP: dict[str, tuple[str, str | None]] = {
    "template_lockfree_queue": ("template", "lockfree_queue"),
    "template_union_to_enum": ("template", "union_to_enum"),
    "template_trait_from_class": ("template", "trait_from_class"),
    "template_or_translation_error": ("template", None),
    "missing_zmq_msg_flags": ("template", "ffi_layer"),
    "semantic_mismatch": ("code", None),
    "missing_rust_project": ("environment", None),
}

_ACTION_MAP: dict[str, str] = {
    "template": "update_template",
    "pattern": "update_pattern",
    "code": "retranslate_file",
    "environment": "report_user",
}


def diagnose(report: dict[str, Any]) -> dict[str, Any]:
    """Classify verification failures by root cause layer."""
    failures: list[dict[str, Any]] = []
    for check in report.get("checks", []):
        if check.get("status") != "fail":
            continue
        cause = check.get("suspected_cause", "")
        layer, root_id = _CAUSE_MAP.get(cause, ("code", None))

        # Heuristic: pipe failures are likely lockfree_queue template issues
        if layer == "code" and "pipe" in check.get("message", "").lower():
            layer, root_id = "template", "lockfree_queue"

        failures.append({
            "check_id": check["id"],
            "root_cause_layer": layer,
            "root_cause_id": root_id,
            "issue": check.get("message", ""),
            "recommended_action": _ACTION_MAP.get(layer, "report_user"),
            "recommended_target": root_id or check.get("file"),
        })

    actionable = all(f["root_cause_layer"] != "environment" for f in failures)
    return {
        "failures": failures,
        "is_actionable": bool(failures) and actionable,
        "requires_human": any(f["root_cause_layer"] == "environment" for f in failures),
    }


def repair(diagnosis: dict[str, Any], skill_dir: str, override_dir: str | None = None) -> dict[str, Any]:
    """Patch templates: copy from skill_dir to override_dir, then append corrective note."""
    failures = diagnosis.get("failures", [])
    if not failures:
        return {"status": "nothing_to_repair"}

    f = failures[0]
    if f["root_cause_layer"] != "template" or not f["root_cause_id"]:
        return {"status": "not_auto_repairable", "layer": f["root_cause_layer"]}

    root_id = f["root_cause_id"]
    skill_template = Path(skill_dir) / "references" / "templates" / f"{root_id}.txt"
    if not skill_template.exists():
        return {"status": "error", "message": f"Template not found: {skill_template}"}

    out_dir = Path(override_dir or ".c2r/templates")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_template = out_dir / f"{root_id}.txt"

    if not out_template.exists():
        out_template.write_text(skill_template.read_text(encoding="utf-8"), encoding="utf-8")

    text = out_template.read_text(encoding="utf-8")
    note = f"\n\n## CORRECTIVE NOTE ({f['issue']})\n\nAuto-generated: ensure template avoids issue '{f['issue']}'.\n"
    out_template.write_text(text + note, encoding="utf-8")
    return {"status": "patched", "patched_file": str(out_template), "source_template": str(skill_template)}


def record_lesson(diagnosis: dict[str, Any], action: str, lessons_path: str) -> None:
    """Append a lesson to lessons.md."""
    failures = diagnosis.get("failures", [])
    if not failures:
        return

    path = Path(lessons_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    f = failures[0]

    entry = f"""
## {datetime.now().isoformat()}: {f.get('issue', 'unknown')}

- **Check**: `{f.get('check_id')}`
- **Root cause layer**: `{f.get('root_cause_layer')}`
- **Root cause ID**: `{f.get('root_cause_id')}`
- **Action taken**: {action}

"""
    with path.open("a", encoding="utf-8") as fh:
        fh.write(entry)
