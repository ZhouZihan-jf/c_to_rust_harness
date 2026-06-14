from cpp_to_rust.self_repair import diagnose, repair, record_lesson


def test_diagnose_template_failure():
    report = {
        "phase": "core",
        "overall": "fail",
        "checks": [
            {
                "id": "cargo_test_core", "status": "fail",
                "category": "test_failure", "message": "pipe flush test failed",
                "suspected_cause": "template_lockfree_queue",
            }
        ],
    }
    d = diagnose(report)
    assert d["failures"][0]["root_cause_layer"] == "template"
    assert d["failures"][0]["root_cause_id"] == "lockfree_queue"
    assert d["is_actionable"] is True
    assert d["requires_human"] is False


def test_diagnose_environment_failure():
    report = {
        "phase": "core", "overall": "fail",
        "checks": [
            {
                "id": "cargo_check", "status": "fail",
                "category": "environment_error", "message": "No Cargo.toml",
                "suspected_cause": "missing_rust_project",
            }
        ],
    }
    d = diagnose(report)
    assert d["is_actionable"] is False
    assert d["requires_human"] is True


def test_diagnose_all_pass():
    report = {"phase": "core", "overall": "pass", "checks": []}
    d = diagnose(report)
    assert d["failures"] == []


def test_repair_template(tmp_path):
    skill_dir = tmp_path / "skill"
    skill_template_dir = skill_dir / "references" / "templates"
    skill_template_dir.mkdir(parents=True)
    (skill_template_dir / "lockfree_queue.txt").write_text("OLD", encoding="utf-8")

    override_dir = tmp_path / "overrides"

    diagnosis = {
        "failures": [{
            "root_cause_layer": "template",
            "root_cause_id": "lockfree_queue",
            "issue": "flush_semantics_lost",
        }],
    }
    result = repair(diagnosis, str(skill_dir), str(override_dir))
    assert result["status"] == "patched"
    assert result["source_template"] == str(skill_template_dir / "lockfree_queue.txt")
    assert result["patched_file"] == str(override_dir / "lockfree_queue.txt")

    # Verify override was created with original content + note
    text = (override_dir / "lockfree_queue.txt").read_text(encoding="utf-8")
    assert "OLD" in text
    assert "CORRECTIVE NOTE" in text

    # Verify skill template was NOT modified
    skill_text = (skill_template_dir / "lockfree_queue.txt").read_text(encoding="utf-8")
    assert skill_text == "OLD"


def test_repair_template_uses_existing_override(tmp_path):
    skill_dir = tmp_path / "skill"
    skill_template_dir = skill_dir / "references" / "templates"
    skill_template_dir.mkdir(parents=True)
    (skill_template_dir / "lockfree_queue.txt").write_text("SKILL", encoding="utf-8")

    override_dir = tmp_path / "overrides"
    override_dir.mkdir(parents=True)
    (override_dir / "lockfree_queue.txt").write_text("OVERRIDE", encoding="utf-8")

    diagnosis = {
        "failures": [{
            "root_cause_layer": "template",
            "root_cause_id": "lockfree_queue",
            "issue": "new_issue",
        }],
    }
    result = repair(diagnosis, str(skill_dir), str(override_dir))
    assert result["status"] == "patched"
    text = (override_dir / "lockfree_queue.txt").read_text(encoding="utf-8")
    assert "OVERRIDE" in text
    assert "CORRECTIVE NOTE" in text
    assert "SKILL" not in text


def test_repair_nothing_to_do():
    diagnosis = {"failures": []}
    result = repair(diagnosis, ".")
    assert result["status"] == "nothing_to_repair"


def test_record_lesson(tmp_path):
    lessons = tmp_path / "lessons.md"
    diagnosis = {
        "failures": [{
            "check_id": "cargo_test_core",
            "root_cause_layer": "template",
            "root_cause_id": "lockfree_queue",
            "issue": "flush_bug",
        }],
    }
    record_lesson(diagnosis, "updated template", str(lessons))
    text = lessons.read_text(encoding="utf-8")
    assert "flush_bug" in text
    assert "lockfree_queue" in text
