"""c2r CLI entry point — 3 commands: analyze, verify, self-repair."""

import json
import subprocess
from pathlib import Path

import click


@click.group()
@click.version_option(version="0.1.0")
def main() -> None:
    """cpp-to-rust: AI-driven C++ to Rust rewriting tools."""


@main.command()
@click.argument("project_path")
@click.option("--output", "-o", default="analysis.json", help="Output JSON path")
def analyze(project_path: str, output: str) -> None:
    """Scan a C++ project and write structured analysis JSON."""
    from cpp_to_rust.analyzer import analyze_project as _analyze

    result = _analyze(project_path)
    Path(output).write_text(json.dumps(result, indent=2), encoding="utf-8")
    click.echo(f"Analysis written to {output}")


@main.command()
@click.argument("rust_project")
@click.option("--phase", default="all", help="Phase to verify")
@click.option("--output", "-o", default="report.json", help="Output report path")
def verify(rust_project: str, phase: str, output: str) -> None:
    """Verify a Rust project via cargo check."""
    checks: list[dict] = []

    cargo_toml = Path(rust_project) / "Cargo.toml"
    if not cargo_toml.exists():
        checks.append({
            "id": "cargo_check", "status": "fail",
            "category": "environment_error",
            "message": f"No Cargo.toml found in {rust_project}",
            "suspected_cause": "missing_rust_project",
        })
    else:
        try:
            proc = subprocess.run(
                ["cargo", "check", "--workspace"],
                cwd=rust_project, capture_output=True, text=True, timeout=120,
            )
            checks.append({
                "id": "cargo_check",
                "status": "pass" if proc.returncode == 0 else "fail",
                "category": "code_error" if proc.returncode != 0 else "compile_gate",
                "message": proc.stderr.strip().splitlines()[-1] if proc.stderr else "ok",
                "suspected_cause": "template_or_translation_error" if proc.returncode != 0 else None,
            })
        except FileNotFoundError:
            checks.append({
                "id": "cargo_check", "status": "fail",
                "category": "environment_error",
                "message": "cargo not found on PATH",
                "suspected_cause": "missing_rust_project",
            })

    overall = "pass" if all(c["status"] == "pass" for c in checks) else "fail"
    report = {"phase": phase, "overall": overall, "checks": checks}
    Path(output).write_text(json.dumps(report, indent=2), encoding="utf-8")
    click.echo(f"Verification report written to {output}")


@main.command()
@click.option("--report", required=True, help="Path to verification report JSON")
@click.option("--skill-dir", required=True, help="Path to skill directory (with references/templates/)")
@click.option("--override-dir", default=".c2r/templates", help="Local template override directory")
@click.option("--lessons", default="lessons.md", help="Path to lessons.md")
def self_repair(report: str, skill_dir: str, override_dir: str, lessons: str) -> None:
    """Diagnose → repair → record lesson in one step."""
    from cpp_to_rust.self_repair import diagnose as _diag
    from cpp_to_rust.self_repair import repair as _repair
    from cpp_to_rust.self_repair import record_lesson as _lesson

    report_data = json.loads(Path(report).read_text(encoding="utf-8"))
    diag = _diag(report_data)
    click.echo(json.dumps({"diagnosis": diag}, indent=2))

    if diag["is_actionable"]:
        repair_result = _repair(diag, skill_dir, override_dir)
        click.echo(json.dumps({"repair": repair_result}, indent=2))
        _lesson(diag, f"auto-repair: {repair_result.get('status')}", lessons)
        click.echo(f"Lesson recorded in {lessons}")
    else:
        click.echo("Not actionable — requires human review.")


if __name__ == "__main__":
    main()
