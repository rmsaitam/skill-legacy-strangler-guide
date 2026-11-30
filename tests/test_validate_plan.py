from __future__ import annotations

import json
from pathlib import Path

import validate_plan as vp


def make_plan(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "plan.md"
    path.write_text(text, encoding="utf-8")
    return path


def test_valid_fixture_passes(fixtures: Path) -> None:
    path = fixtures / "valid_strangler_plan.md"
    report, stats = vp.validate_files([str(path)])
    assert report.errors == []
    assert report.warnings == []
    assert stats == {"files": 1, "sections": 5, "stages": 4}


def test_wrong_title(tmp_path: Path, valid_plan_text: str) -> None:
    text = valid_plan_text.replace(vp.TITLE, "# Wrong Title", 1)
    report, _ = vp.validate_files([str(make_plan(tmp_path, text))])
    assert any(issue.code == "wrong-title" for issue in report.errors)


def test_section_order_and_duplicate(tmp_path: Path, valid_plan_text: str) -> None:
    out_of_order = valid_plan_text.replace("## 2. Seam Boundary", "## 9. Wrong Boundary", 1)
    report, _ = vp.validate_files([str(make_plan(tmp_path, out_of_order))])
    assert any(issue.code == "section-order" for issue in report.errors)
    assert any(issue.code == "unexpected-section" for issue in report.errors)

    duplicated = valid_plan_text.replace(
        "## 1. Executive Summary\n", "## 1. Executive Summary\n## 1. Executive Summary\n", 1
    )
    report, _ = vp.validate_files([str(make_plan(tmp_path, duplicated))])
    assert any(issue.code == "duplicate-section" for issue in report.errors)


def test_missing_separator(tmp_path: Path, valid_plan_text: str) -> None:
    text = valid_plan_text.replace("\n---\n\n# Migration Data", "\n# Migration Data", 1)
    report, _ = vp.validate_files([str(make_plan(tmp_path, text))])
    assert any(issue.code == "missing-separator" for issue in report.errors)


def test_missing_label_and_short_section(tmp_path: Path, valid_plan_text: str) -> None:
    missing = "\n".join(
        line for line in valid_plan_text.splitlines() if not line.startswith("* **Rollback Switch:**")
    )
    report, _ = vp.validate_files([str(make_plan(tmp_path, missing))])
    assert any(issue.code == "missing-label" for issue in report.errors)

    prefix = valid_plan_text.split("## 2. Seam Boundary", 1)[0]
    short = prefix + "## 2. Seam Boundary\n* **Inputs:** value\n"
    report, _ = vp.validate_files([str(make_plan(tmp_path, short))])
    assert any(issue.code == "missing-label" for issue in report.errors)


def test_wrong_status_and_coupling(tmp_path: Path, valid_plan_text: str) -> None:
    text = valid_plan_text.replace(vp.STATUS, "Approved for merge", 1)
    text = text.replace("Low - stateless", "Unknown - stateless", 1)
    report, _ = vp.validate_files([str(make_plan(tmp_path, text))])
    codes = {issue.code for issue in report.errors}
    assert "wrong-status" in codes
    assert "wrong-coupling" in codes


def test_placeholder_error(tmp_path: Path, valid_plan_text: str) -> None:
    text = valid_plan_text.replace("* **Target Seam:**", "TODO * **Target Seam:**", 1)
    report, _ = vp.validate_files([str(make_plan(tmp_path, text))])
    assert any(issue.code == "placeholder" for issue in report.errors)


def test_secret_and_redaction(tmp_path: Path, valid_plan_text: str) -> None:
    secret = valid_plan_text + "\napi_key = abcdefgh1234\n"
    report, _ = vp.validate_files([str(make_plan(tmp_path, secret))])
    assert any(issue.code == "secret" for issue in report.errors)

    redacted = valid_plan_text + "\napi_key = [REDACTED]\n"
    report, _ = vp.validate_files([str(make_plan(tmp_path, redacted))])
    assert not any(issue.code == "secret" for issue in report.errors)


def test_approval_language_warning(tmp_path: Path, valid_plan_text: str) -> None:
    report, _ = vp.validate_files([str(make_plan(tmp_path, valid_plan_text + "\nLGTM\n"))])
    assert any(issue.code == "approval-language" for issue in report.warnings)


def test_destructive_sql_warning(tmp_path: Path, valid_plan_text: str) -> None:
    risky = valid_plan_text + "\nDROP TABLE checkout_audit\n"
    report, _ = vp.validate_files([str(make_plan(tmp_path, risky))])
    assert any(issue.code == "destructive-sql" for issue in report.warnings)

    approved = valid_plan_text.replace(
        "* **Validation Commands and Results:** Executed",
        "* **Validation Commands and Results:** Authorized by the user; executed",
        1,
    )
    approved += "\nDROP TABLE checkout_audit\n"
    report, _ = vp.validate_files([str(make_plan(tmp_path, approved))])
    assert not any(issue.code == "destructive-sql" for issue in report.warnings)


def test_empty_file(tmp_path: Path) -> None:
    report, _ = vp.validate_files([str(make_plan(tmp_path, ""))])
    assert report.errors


def test_missing_file_aggregate(tmp_path: Path) -> None:
    report, stats = vp.validate_files([str(tmp_path / "absent.md")])
    assert any(issue.code == "missing-file" for issue in report.errors)
    assert stats == {"files": 0, "sections": 0, "stages": 0}


def test_mask_fences_and_parse_headings() -> None:
    lines = ["```bash", "echo LGTM", "```", "~~~text", "TODO", "~~~", "## 1. Executive Summary"]
    masked = vp.mask_fences(lines)
    assert "LGTM" not in masked[1]
    assert "TODO" not in masked[4]
    headings = vp.parse_headings(["# Title", "text", "## 1. Executive Summary"])
    assert [heading.level for heading in headings] == [1, 2]


def test_find_label_and_count_content_lines() -> None:
    lines = ["## 1. Executive Summary", "* **Status:** Proposed (No Traffic Shifted)", "", "body"]
    assert vp.find_label(lines, 0, len(lines), "Status") == ("Proposed (No Traffic Shifted)", 2)
    assert vp.find_label(lines, 0, len(lines), "Absent") == (None, 1)
    assert vp.count_content_lines(lines, 0, len(lines)) == 2


def test_format_issue() -> None:
    issue = vp.Issue("error", "code", "message", 7)
    assert "[ERROR] code: message (plan.md:7)" == vp.format_issue(issue, "plan.md")


def test_cli_json_and_strict(fixtures: Path, tmp_path: Path, capsys) -> None:
    valid = fixtures / "valid_strangler_plan.md"
    assert vp.main([str(valid), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "pass"
    assert payload["stats"]["stages"] == 4

    text = valid.read_text(encoding="utf-8") + "\nLGTM\n"
    path = make_plan(tmp_path, text)
    assert vp.main([str(path)]) == 0
    capsys.readouterr()
    assert vp.main([str(path), "--strict"]) == 1
    assert "Errors:" in capsys.readouterr().out
