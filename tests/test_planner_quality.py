import json

from tools.check_planner_quality import check_coverage, nesting


def test_coverage_counts_only_product_sources_and_enforces_both_limits(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    product = source / "product.c"
    product.touch()
    report = tmp_path / "coverage.json"

    def file_summary(file, lines, branches):
        return {
            "filename": str(file),
            "summary": {"lines": {"count": 100, "covered": lines},
                        "branches": {"count": 100, "covered": branches}},
        }

    def write_report(lines, branches):
        files = [file_summary(product, lines, branches),
                 file_summary(tmp_path / "generated.c", 100, 100)]
        report.write_text(json.dumps({"data": [{"files": files}]}))

    write_report(90, 80)
    assert check_coverage(source, report)
    write_report(89, 100)
    assert not check_coverage(source, report)
    write_report(100, 79)
    assert not check_coverage(source, report)


def test_coverage_requires_a_report_for_every_product_translation_unit(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    covered = source / "covered.c"
    covered.touch()
    (source / "missing.c").touch()
    report = tmp_path / "coverage.json"
    metric = {"count": 10, "covered": 10}
    report.write_text(json.dumps({"data": [{"files": [{
        "filename": str(covered), "summary": {"lines": metric, "branches": metric}
    }]}]}))
    assert not check_coverage(source, report)


def test_nesting_counts_nested_control_and_keeps_else_if_at_same_level():
    inner = {"kind": "IfStmt", "inner": [{"kind": "WhileStmt"}]}
    assert nesting({"kind": "IfStmt", "hasElse": True, "inner": [{"kind": "CompoundStmt"}, inner]}) == 2
    assert nesting({"kind": "IfStmt", "inner": [{"kind": "CompoundStmt", "inner": [inner]}]}) == 3
