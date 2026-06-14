import subprocess
import sys


def test_cli_version():
    result = subprocess.run(
        [sys.executable, "-m", "cpp_to_rust.cli", "--version"],
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    assert "0.1.0" in result.stdout


def test_cli_help_shows_three_commands():
    result = subprocess.run(
        [sys.executable, "-m", "cpp_to_rust.cli", "--help"],
        capture_output=True, text=True,
    )
    assert "analyze" in result.stdout
    assert "verify" in result.stdout
    assert "self-repair" in result.stdout
    # Old commands should not appear
    assert "plan" not in result.stdout
    assert "translate" not in result.stdout
    assert "diagnose" not in result.stdout


def test_analyze_command(tmp_path):
    output = tmp_path / "analysis.json"
    result = subprocess.run(
        [sys.executable, "-m", "cpp_to_rust.cli", "analyze",
         "tests/fixtures/sample-cpp-project", "-o", str(output)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    assert output.exists()


def test_verify_no_cargo_project(tmp_path):
    empty_dir = tmp_path / "no-cargo"
    empty_dir.mkdir()
    output = tmp_path / "report.json"
    result = subprocess.run(
        [sys.executable, "-m", "cpp_to_rust.cli", "verify",
         str(empty_dir), "-o", str(output)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    assert output.exists()
