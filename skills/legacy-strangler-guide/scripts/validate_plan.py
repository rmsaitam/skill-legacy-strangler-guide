from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable

TITLE = "# Strangler Migration Plan"
DATA_HEADING = "# Migration Data (Fill in below)"
SEPARATOR = "---"
STATUS = "Proposed (No Traffic Shifted)"
COUPLING_LEVELS = ("Low", "Medium", "High")
SECTION_TITLES = (
    "## 1. Executive Summary",
    "## 2. Seam Boundary",
    "## 3. Interception Strategy",
    "## 4. Incremental Rollout",
    "## 5. Parity, Observability and Rollback",
)
EXPECTED_TITLES = (*SECTION_TITLES, DATA_HEADING)
SECTION_LABELS = {
    1: ("Target Seam", "Coupling Level", "Status"),
    2: (
        "Inputs",
        "Outputs",
        "Side Effects",
        "Shared Data Dependencies",
        "Consumers / Readers / Writers",
    ),
    3: ("Mechanism", "Anti-Corruption Layer", "Rollback Switch"),
    4: (
        "Stage 1 - Shadow / Dark Launch",
        "Stage 2 - Read Switch (Canary)",
        "Stage 3 - Write Switch (Dual-Write / CDC)",
        "Stage 4 - Decommission",
    ),
    5: (
        "Parity Test Criteria",
        "Observability",
        "Rollback Trigger & Action",
        "Stability Window",
        "Validation Commands and Results",
    ),
}
DATA_LABELS = (
    "Stack / Technologies involved",
    "Legacy component and evidence",
    "New implementation and evidence",
    "Shared tables / consumers",
    "Untrusted inputs and secrets handling",
)
SECTION_MIN_LINES = {1: 3, 2: 5, 3: 3, 4: 4, 5: 5}
PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|TBD|FIXME)\b"
    r"|(?i:\[insert\b|<insert\b|\[placeholder\b|<placeholder\b|\bTO\s+FILL\b|"
    r"lorem\s+ipsum|\[Fill\b|\[Describe\b|\[Paste\b|\[e\.g\.)"
)
SECRET_PATTERNS = (
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    re.compile(r"(?i:authorization:\s*bearer\s+[A-Za-z0-9._-]{10,})"),
    re.compile(r"(?i:\b(?:password|passwd|api[_-]?key|secret)\s*[:=]\s*[A-Za-z0-9!@#$%^&*]{8,})"),
)
APPROVAL_RE = re.compile(r"(?i:\b(?:LGTM|Ship it|Approved for merge)\b)")
DESTRUCTIVE_RE = re.compile(
    r"(?i:\b(?:DROP\s+TABLE|TRUNCATE\s+TABLE|DELETE\s+FROM|ALTER\s+TABLE)\b)"
)
AUTHORIZATION_RE = re.compile(r"(?i:\b(?:authoriz(?:ed|ation)|approved)\b)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


@dataclass(frozen=True)
class Issue:
    severity: str
    code: str
    message: str
    line: int = 0


@dataclass(frozen=True)
class Heading:
    level: int
    title: str
    index: int
    line: int


@dataclass
class Report:
    issues: list[Issue] = field(default_factory=list)

    @property
    def errors(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "warning"]

    def error(self, code: str, message: str, line: int = 0) -> None:
        self.issues.append(Issue("error", code, message, line))

    def warning(self, code: str, message: str, line: int = 0) -> None:
        self.issues.append(Issue("warning", code, message, line))

    def to_dict(self, paths: Iterable[str], stats: dict[str, int]) -> dict[str, object]:
        return {
            "status": "pass" if not self.errors else "fail",
            "files": list(paths),
            "stats": stats,
            "errors": len(self.errors),
            "warnings": len(self.warnings),
            "issues": [asdict(issue) for issue in self.issues],
        }


def mask_fences(lines: list[str]) -> list[str]:
    masked: list[str] = []
    fence: str | None = None
    for line in lines:
        stripped = line.strip()
        if fence is None:
            match = re.match(r"^(```+|~~~+)", stripped)
            if match:
                fence = match.group(1)[0]
                masked.append("")
                continue
            masked.append(line)
            continue
        masked.append("")
        if stripped.startswith(fence * 3):
            fence = None
    return [re.sub(r"`[^`]*`", "", line) for line in masked]


def parse_headings(lines: list[str]) -> list[Heading]:
    headings: list[Heading] = []
    for index, line in enumerate(lines):
        match = HEADING_RE.match(line)
        if match:
            headings.append(Heading(len(match.group(1)), match.group(0).strip(), index, index + 1))
    return headings


def find_label(
    lines: list[str], start: int, end: int, label: str
) -> tuple[str | None, int]:
    pattern = re.compile(rf"^\s*\*\s+\*\*{re.escape(label)}:\*\*\s*(.*?)\s*$")
    for index in range(start + 1, end):
        match = pattern.match(lines[index])
        if match:
            return match.group(1), index + 1
    return None, start + 1


def count_content_lines(lines: list[str], start: int, end: int) -> int:
    return sum(1 for line in lines[start + 1 : end] if line.strip())


def validate_title(lines: list[str], report: Report) -> None:
    first = next((index + 1 for index, line in enumerate(lines) if line.strip()), 0)
    if first == 0 or lines[first - 1].strip() != TITLE:
        report.error("wrong-title", f"First content line must be exactly {TITLE}.", first)


def validate_sections(
    lines: list[str], headings: list[Heading], report: Report
) -> dict[str, tuple[int, int]]:
    found = [heading for heading in headings if heading.title in EXPECTED_TITLES]
    actual = tuple(heading.title for heading in found)
    if actual != EXPECTED_TITLES:
        report.error(
            "section-order",
            "Expected sections 1 through 5 followed by the migration data heading, exactly once and in order.",
            found[0].line if found else 0,
        )
    for title in EXPECTED_TITLES:
        count = sum(1 for heading in headings if heading.title == title)
        if count > 1:
            report.error("duplicate-section", f"Duplicate section {title}.", 0)
    data_index = next((h.index for h in headings if h.title == DATA_HEADING), len(lines))
    for heading in headings:
        if heading.index >= data_index:
            continue
        if heading.level == 2 and heading.title not in SECTION_TITLES:
            report.error(
                "unexpected-section",
                f"Unexpected H2 before migration data: {heading.title}.",
                heading.line,
            )
    for heading in headings:
        if heading.index > data_index and heading.level <= 2:
            report.error(
                "unexpected-section",
                f"Unexpected H1 or H2 after migration data: {heading.title}.",
                heading.line,
            )
    bounds: dict[str, tuple[int, int]] = {}
    for position, heading in enumerate(found):
        end = found[position + 1].index if position + 1 < len(found) else len(lines)
        bounds[heading.title] = (heading.index, end)
    return bounds


def validate_data(lines: list[str], bounds: dict[str, tuple[int, int]], report: Report) -> None:
    data_bounds = bounds.get(DATA_HEADING)
    if data_bounds is None:
        return
    data_index, data_end = data_bounds
    previous = data_index - 1
    while previous >= 0 and not lines[previous].strip():
        previous -= 1
    if previous < 0 or lines[previous].strip() != SEPARATOR:
        report.error(
            "missing-separator",
            f"Section 5 must be followed by a single {SEPARATOR} separator.",
            data_index + 1,
        )
    for label in DATA_LABELS:
        value, line = find_label(lines, data_index, data_end, label)
        if not value:
            report.error("missing-label", f"Missing or empty data label {label}.", line)


def validate_sections_content(
    lines: list[str], bounds: dict[str, tuple[int, int]], report: Report
) -> None:
    for number, title in enumerate(SECTION_TITLES, start=1):
        section = bounds.get(title)
        if section is None:
            continue
        start, end = section
        if count_content_lines(lines, start, end) < SECTION_MIN_LINES[number]:
            report.error(
                "short-section",
                f"Section {number} has fewer than {SECTION_MIN_LINES[number]} content lines.",
                start + 1,
            )
        for label in SECTION_LABELS[number]:
            value, line = find_label(lines, start, end, label)
            if not value:
                report.error("missing-label", f"Missing or empty label {label}.", line)
                continue
            if label == "Status" and value != STATUS:
                report.error("wrong-status", f"Status must be exactly {STATUS}.", line)
            if label == "Coupling Level" and value.split()[0] not in COUPLING_LEVELS:
                report.error(
                    "wrong-coupling",
                    "Coupling Level must start with Low, Medium, or High.",
                    line,
                )


def validate_text(
    lines: list[str], report: Report, bounds: dict[str, tuple[int, int]]
) -> None:
    masked = mask_fences(lines)
    for index, line in enumerate(masked):
        if PLACEHOLDER_RE.search(line):
            report.error("placeholder", "Placeholder text is not allowed.", index + 1)
        if "[REDACTED]" in line:
            continue
        for pattern in SECRET_PATTERNS:
            if pattern.search(line):
                report.error("secret", "Possible live secret; use [REDACTED].", index + 1)
                break
        if APPROVAL_RE.search(line):
            report.warning(
                "approval-language", "Do not end with approval language.", index + 1
            )
    joined = "\n".join(masked)
    section5 = bounds.get(SECTION_TITLES[4], (0, len(lines)))
    evidence = "\n".join(masked[section5[0] : section5[1]])
    if DESTRUCTIVE_RE.search(joined) and not AUTHORIZATION_RE.search(evidence):
        report.warning(
            "destructive-sql",
            "Destructive SQL requires recorded authorization evidence in section 5.",
            0,
        )


def validate_one(path: Path, report: Report) -> dict[str, int]:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        report.error("missing-file", f"Report file not found: {path}", 0)
        return {"files": 0, "sections": 0, "stages": 0}
    lines = text.splitlines()
    headings = parse_headings(lines)
    bounds = validate_sections(lines, headings, report)
    validate_title(lines, report)
    validate_data(lines, bounds, report)
    validate_sections_content(lines, bounds, report)
    validate_text(lines, report, bounds)
    stages = sum(
        1
        for label in SECTION_LABELS[4]
        if find_label(lines, *bounds.get(SECTION_TITLES[3], (0, len(lines))), label)[0]
    )
    return {
        "files": 1,
        "sections": sum(1 for title in SECTION_TITLES if title in bounds),
        "stages": stages,
    }


def validate_files(paths: Iterable[str]) -> tuple[Report, dict[str, int]]:
    report = Report()
    stats = {"files": 0, "sections": 0, "stages": 0}
    for raw in paths:
        summary = validate_one(Path(raw), report)
        for key in stats:
            stats[key] += summary[key]
    return report, stats


def format_issue(issue: Issue, path: str) -> str:
    label = "ERROR" if issue.severity == "error" else "WARNING"
    location = f"{path}:{issue.line}" if issue.line else path
    return f"[{label}] {issue.code}: {issue.message} ({location})"


def print_report(
    report: Report, paths: list[str], stats: dict[str, int], json_output: bool
) -> None:
    if json_output:
        print(json.dumps(report.to_dict(paths, stats), indent=2))
        return
    for issue in report.issues:
        print(format_issue(issue, paths[0] if len(paths) == 1 else "<multiple>"))
    verdict = "FAIL" if report.errors else "PASS"
    print(
        f"{verdict}: {stats['files']} file(s), {stats['sections']} section(s), "
        f"{stats['stages']} stage(s)."
    )
    print(f"Errors: {len(report.errors)}. Warnings: {len(report.warnings)}.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate STRANGLER-PLAN.md artifacts.")
    parser.add_argument("paths", nargs="+", help="Plan files to validate.")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable output.")
    args = parser.parse_args(argv)
    report, stats = validate_files(args.paths)
    print_report(report, args.paths, stats, args.json)
    if report.errors or (args.strict and report.warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
