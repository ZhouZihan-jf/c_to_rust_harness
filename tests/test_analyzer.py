from cpp_to_rust.analyzer import analyze_project, PATTERNS


def test_analyze_sample_project():
    result = analyze_project("tests/fixtures/sample-cpp-project")
    assert result["summary"]["files"] >= 2
    assert result["summary"]["lines"] > 0
    assert "i_engine" in result["class_hierarchy"]
    assert result["class_hierarchy"]["i_engine"]["kind"] == "base"
    assert "src/zmtp_engine.hpp" in result["dependency_graph"]
    assert "virtual_base_class" in result["pattern_matches"]
    assert len(result["pattern_matches"]["virtual_base_class"]) >= 1


def test_patterns_all_defined():
    assert "virtual_base_class" in PATTERNS
    assert "tagged_union" in PATTERNS
    assert "factory_switch" in PATTERNS
    assert "refcount_lifecycle" in PATTERNS
    assert "lockfree_cas" in PATTERNS
    assert "platform_ifdef" in PATTERNS
    assert "errno_error" in PATTERNS
    for pid, pdef in PATTERNS.items():
        assert "regex" in pdef, f"{pid} missing regex"
        assert "name" in pdef, f"{pid} missing name"
        assert "skill_template" in pdef, f"{pid} missing skill_template"


def test_analyze_no_cpp_files(tmp_path):
    result = analyze_project(str(tmp_path))
    assert result["summary"]["files"] == 0
    assert result["summary"]["lines"] == 0
