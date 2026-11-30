from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable

PLUGIN_NAME = "legacy-strangler-guide"
VERSION = "0.1.0"
REPOSITORY = "rmsaitam/skill-legacy-strangler-guide"
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
BRAND_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
YAML_PAIR_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_-]*):\s*(.*?)\s*$")
PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|TBD|FIXME)\b"
    r"|(?i:\[insert\b|<insert\b|\[placeholder\b|<placeholder\b|\bTO\s+FILL\b|"
    r"lorem\s+ipsum|\[Fill\b|\[Describe\b|\[Paste\b|\[e\.g\.)"
)
REQUIRED_FILES = (
    "plugin.json",
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".codex-plugin/plugin.json",
    ".cursor-plugin/plugin.json",
    ".cursor-plugin/marketplace.json",
    ".github/plugin/marketplace.json",
    ".agents/plugins/marketplace.json",
    "agents/openai.yaml",
    "assets/icon.svg",
    "assets/logo.svg",
    "commands/legacy-strangler-guide.md",
    "commands/legacy-strangler-guide-apply.md",
    "commands/legacy-strangler-guide-validate.md",
    "skills/legacy-strangler-guide/SKILL.md",
    "skills/legacy-strangler-guide/references/seam-mapping.md",
    "skills/legacy-strangler-guide/references/interception-patterns.md",
    "skills/legacy-strangler-guide/references/parity-testing.md",
    "skills/legacy-strangler-guide/references/migration-checklist.md",
    "skills/legacy-strangler-guide/references/plan-contract.md",
    "skills/legacy-strangler-guide/references/security-and-evidence.md",
    "skills/legacy-strangler-guide/references/validation-checklist.md",
    "skills/legacy-strangler-guide/scripts/validate_plan.py",
    "scripts/validate_plugin.py",
    "tests/conftest.py",
    "tests/test_validate_plan.py",
    "tests/test_validate_plugin.py",
    "tests/fixtures/valid_strangler_plan.md",
    "README.md",
    "LICENSE",
    "Makefile",
    ".gitignore",
    ".github/workflows/ci.yml",
    "pyproject.toml",
)
SKILL_REQUIRED_TEXT = (
    "STRANGLER-PLAN.md",
    "Seam Boundary",
    "Low",
    "Medium",
    "High",
    "Anti-Corruption Layer",
    "Shadow / Dark Launch",
    "Read Switch (Canary)",
    "Write Switch (Dual-Write / CDC)",
    "Decommission",
    "Parity Test Criteria",
    "Observability",
    "Rollback Trigger & Action",
    "authorization",
    "validate_plan.py",
    "markdown",
)
COMMAND_REQUIRED_TEXT = {
    "commands/legacy-strangler-guide.md": (
        "STRANGLER-PLAN.md",
        "Seam Boundary",
        "authorization",
    ),
    "commands/legacy-strangler-guide-apply.md": (
        "STRANGLER-PLAN.md",
        "authorization",
        "Rollback Switch",
    ),
    "commands/legacy-strangler-guide-validate.md": (
        "STRANGLER-PLAN.md",
        "validate_plan.py",
        "--strict",
    ),
}
README_REQUIRED_TEXT = (
    "legacy-strangler-guide",
    "STRANGLER-PLAN.md",
    "Seam Boundary",
    "Rollback Trigger & Action",
    "authorization",
    "validate_plan.py",
    "MIT",
    "Install",
)
COVERAGE_REQUIRED_TEXT = (
    "--cov=skills/legacy-strangler-guide/scripts",
    "--cov=scripts",
    "--cov-fail-under=80",
)
SCAN_SUFFIXES = {".md", ".json", ".yaml", ".yml", ".toml"}
EXCLUDED_PARTS = {".git", ".pytest_cache", "__pycache__", ".venv", "tests", "fixtures"}


class DuplicateKeyError(ValueError):
    pass


@dataclass(frozen=True)
class Issue:
    severity: str
    code: str
    message: str
    path: str


@dataclass
class Report:
    issues: list[Issue] = field(default_factory=list)

    @property
    def errors(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "warning"]

    def error(self, code: str, message: str, path: str) -> None:
        self.issues.append(Issue("error", code, message, path))

    def warning(self, code: str, message: str, path: str) -> None:
        self.issues.append(Issue("warning", code, message, path))

    def to_dict(self) -> dict[str, object]:
        return {
            "status": "pass" if not self.errors else "fail",
            "version": VERSION,
            "errors": len(self.errors),
            "warnings": len(self.warnings),
            "issues": [asdict(issue) for issue in self.issues],
        }


def read_text(root: Path, relative: str, report: Report) -> str:
    path = root / relative
    try:
        return path.read_text(encoding="utf-8")
    except (FileNotFoundError, IsADirectoryError):
        report.error("missing-file", f"Required file not found: {relative}", relative)
        return ""


def load_json(root: Path, relative: str, report: Report) -> dict[str, object]:
    def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise DuplicateKeyError(key)
            result[key] = value
        return result

    text = read_text(root, relative, report)
    if not text:
        return {}
    try:
        value = json.loads(text, object_pairs_hook=unique)
    except (json.JSONDecodeError, DuplicateKeyError) as error:
        report.error("invalid-json", f"{relative} is invalid JSON: {error}", relative)
        return {}
    if not isinstance(value, dict):
        report.error("invalid-json", f"{relative} must contain a JSON object.", relative)
        return {}
    return value


def parse_frontmatter(text: str) -> dict[str, str] | None:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return None
    values: dict[str, str] = {}
    for line in match.group(1).splitlines():
        pair = YAML_PAIR_RE.match(line)
        if pair:
            values[pair.group(1)] = pair.group(2).strip().strip("\"'")
    return values


def check_required_files(root: Path, report: Report) -> None:
    for relative in REQUIRED_FILES:
        path = root / relative
        if not path.is_file():
            report.error("missing-file", f"Required file not found: {relative}", relative)
            continue
        if path.stat().st_size == 0:
            report.error("empty-file", f"Required file is empty: {relative}", relative)


def check_root_plugin(root: Path, report: Report) -> None:
    data = load_json(root, "plugin.json", report)
    if data.keys() - {"name", "description"}:
        report.error("extra-key", "plugin.json only allows name and description.", "plugin.json")
    if data.get("name") != PLUGIN_NAME:
        report.error("wrong-name", "plugin.json name is wrong.", "plugin.json")
    if not data.get("description"):
        report.error("weak-description", "plugin.json needs a description.", "plugin.json")


def check_claude_plugin(root: Path, report: Report) -> None:
    relative = ".claude-plugin/plugin.json"
    data = load_json(root, relative, report)
    if data.get("name") != PLUGIN_NAME:
        report.error("wrong-name", f"{relative} name is wrong.", relative)
    if data.get("version") != VERSION or not SEMVER_RE.match(str(data.get("version", ""))):
        report.error("wrong-version", f"{relative} version must be {VERSION}.", relative)
    if data.get("license") != "MIT":
        report.error("missing-license", f"{relative} must declare MIT.", relative)
    author = data.get("author")
    if not isinstance(author, dict) or not author.get("name"):
        report.error("missing-author", f"{relative} needs an author name.", relative)
    for key in ("homepage", "repository"):
        if REPOSITORY not in str(data.get(key, "")):
            report.error("wrong-repository", f"{relative} {key} must point to {REPOSITORY}.", relative)
    if not isinstance(data.get("keywords"), list) or not data["keywords"]:
        report.error("missing-keywords", f"{relative} needs keywords.", relative)


def check_codex_plugin(root: Path, report: Report) -> None:
    relative = ".codex-plugin/plugin.json"
    data = load_json(root, relative, report)
    if data.get("name") != PLUGIN_NAME or data.get("version") != VERSION:
        report.error("wrong-metadata", f"{relative} name or version is wrong.", relative)
    if data.get("skills") != "./skills/":
        report.error("wrong-skills-path", f"{relative} skills must be ./skills/.", relative)
    interface = data.get("interface")
    if not isinstance(interface, dict):
        report.error("missing-interface", f"{relative} needs an interface object.", relative)
        return
    for key in ("displayName", "shortDescription", "longDescription", "developerName", "category"):
        if not interface.get(key):
            report.error("missing-interface-field", f"{relative} interface needs {key}.", relative)
    if not BRAND_COLOR_RE.match(str(interface.get("brandColor", ""))):
        report.error("wrong-brand-color", f"{relative} brandColor must be a hex color.", relative)
    for key in ("composerIcon", "logo"):
        asset = str(interface.get(key, ""))
        if asset and not (root / asset).is_file():
            report.error("missing-asset", f"{relative} references missing {asset}.", relative)
    prompts = " ".join(str(item) for item in interface.get("defaultPrompt", []))
    if PLUGIN_NAME not in prompts:
        report.error("missing-skill-invocation", f"{relative} defaultPrompt must mention {PLUGIN_NAME}.", relative)


def check_cursor_plugin(root: Path, report: Report) -> None:
    relative = ".cursor-plugin/plugin.json"
    data = load_json(root, relative, report)
    if data.get("name") != PLUGIN_NAME:
        report.error("wrong-name", f"{relative} name is wrong.", relative)
    for key, expected in (("skills", "./skills/"), ("commands", "./commands/"), ("logo", "./assets/logo.svg")):
        if data.get(key) != expected:
            report.error("wrong-path", f"{relative} {key} must be {expected}.", relative)


def check_marketplaces(root: Path, report: Report) -> None:
    relative = ".claude-plugin/marketplace.json"
    data = load_json(root, relative, report)
    if not data.get("owner"):
        report.error("missing-owner", f"{relative} needs an owner.", relative)
    plugins = data.get("plugins")
    if not isinstance(plugins, list) or not plugins:
        report.error("missing-plugins", f"{relative} needs a plugins list.", relative)
    elif plugins[0].get("source") != "./":
        report.error("wrong-source", f"{relative} plugin source must be ./.", relative)

    relative = ".cursor-plugin/marketplace.json"
    data = load_json(root, relative, report)
    if not data.get("owner") or not isinstance(data.get("metadata"), dict):
        report.error("missing-metadata", f"{relative} needs owner and metadata.", relative)

    relative = ".github/plugin/marketplace.json"
    data = load_json(root, relative, report)
    metadata = data.get("metadata")
    plugins = data.get("plugins")
    if not isinstance(metadata, dict) or metadata.get("version") != VERSION:
        report.error("wrong-version", f"{relative} metadata version must be {VERSION}.", relative)
    if not isinstance(plugins, list) or not plugins or plugins[0].get("version") != VERSION:
        report.error("wrong-version", f"{relative} plugin version must be {VERSION}.", relative)

    relative = ".agents/plugins/marketplace.json"
    data = load_json(root, relative, report)
    source = data.get("source")
    if not isinstance(source, dict) or source.get("source") != "local" or source.get("path") != "./":
        report.error("wrong-source", f"{relative} needs a local source with path ./.", relative)


def check_skill(root: Path, report: Report) -> None:
    relative = f"skills/{PLUGIN_NAME}/SKILL.md"
    text = read_text(root, relative, report)
    if not text:
        return
    frontmatter = parse_frontmatter(text)
    if frontmatter is None:
        report.error("missing-frontmatter", f"{relative} needs YAML frontmatter.", relative)
        return
    if frontmatter.get("name") != PLUGIN_NAME:
        report.error("wrong-name", f"{relative} name is wrong.", relative)
    if len(frontmatter.get("description", "")) < 80:
        report.error("weak-description", f"{relative} description is too short.", relative)
    if frontmatter.get("license") != "MIT":
        report.error("missing-license", f"{relative} must declare MIT.", relative)
    if frontmatter.get("version") != VERSION:
        report.error("wrong-version", f"{relative} version must be {VERSION}.", relative)
    if not frontmatter.get("author"):
        report.error("missing-author", f"{relative} needs an author.", relative)
    base = (root / relative).parent
    for link in re.findall(r"\[[^\]]+\]\(([^)\s]+)\)", text):
        if link.startswith(("http://", "https://", "#", "mailto:")):
            continue
        if not (base / link).exists():
            report.error("missing-reference", f"{relative} references missing {link}.", relative)
    for required in SKILL_REQUIRED_TEXT:
        if required not in text:
            report.error("missing-skill-content", f"{relative} must mention {required}.", relative)


def check_openai_yaml(root: Path, report: Report) -> None:
    relative = "agents/openai.yaml"
    text = read_text(root, relative, report)
    values: dict[str, str] = {}
    for line in text.splitlines():
        pair = YAML_PAIR_RE.match(line)
        if pair:
            values[pair.group(1)] = pair.group(2).strip().strip("\"'")
    for key in ("display_name", "short_description", "default_prompt"):
        if not values.get(key):
            report.error("missing-openai-field", f"{relative} needs {key}.", relative)
    if f"${PLUGIN_NAME}" not in values.get("default_prompt", ""):
        report.error("missing-skill-invocation", f"{relative} must invoke ${PLUGIN_NAME}.", relative)


def check_commands(root: Path, report: Report) -> None:
    for relative, required_text in COMMAND_REQUIRED_TEXT.items():
        text = read_text(root, relative, report)
        frontmatter = parse_frontmatter(text)
        if frontmatter is None:
            report.error("missing-frontmatter", f"{relative} needs frontmatter.", relative)
            continue
        if len(frontmatter.get("description", "")) < 20:
            report.error("weak-description", f"{relative} description is too short.", relative)
        if not frontmatter.get("argument-hint"):
            report.error("missing-argument-hint", f"{relative} needs an argument hint.", relative)
        for required in (PLUGIN_NAME, *required_text):
            if required not in text:
                report.error("missing-command-content", f"{relative} must mention {required}.", relative)


def check_docs(root: Path, report: Report) -> None:
    readme = read_text(root, "README.md", report)
    for required in README_REQUIRED_TEXT:
        if required not in readme:
            report.error("missing-readme-content", f"README.md must mention {required}.", "README.md")
    license_text = read_text(root, "LICENSE", report)
    if not license_text.startswith("MIT License"):
        report.error("invalid-license", "LICENSE must start with MIT License.", "LICENSE")
    if "Copyright (c) 2026 Reginaldo (rmsaitam)" not in license_text:
        report.error("invalid-license", "LICENSE needs the 2026 copyright line.", "LICENSE")
    makefile = read_text(root, "Makefile", report)
    for target in ("test:", "coverage:", "validate:", "check:"):
        if target not in makefile:
            report.error("missing-make-target", f"Makefile is missing {target}.", "Makefile")
    for required in COVERAGE_REQUIRED_TEXT:
        if required not in makefile:
            report.error("missing-coverage-gate", f"Makefile needs {required}.", "Makefile")
    ci = read_text(root, ".github/workflows/ci.yml", report)
    for required in ("pytest", "coverage", "python3 scripts/validate_plugin.py ."):
        if required not in ci:
            report.error("missing-ci-step", f"CI must run {required}.", ".github/workflows/ci.yml")
    gitignore = read_text(root, ".gitignore", report)
    for required in (".coverage", ".env"):
        if required not in gitignore:
            report.error("missing-gitignore", f".gitignore must ignore {required}.", ".gitignore")
    pyproject = read_text(root, "pyproject.toml", report)
    for required in (
        'source = ["skills/legacy-strangler-guide/scripts", "scripts"]',
        "fail_under = 80",
    ):
        if required not in pyproject:
            report.error("missing-coverage-config", f"pyproject.toml needs {required}.", "pyproject.toml")


def check_svg(root: Path, relative: str, report: Report) -> None:
    path = root / relative
    try:
        tree = ET.parse(path)
    except (ET.ParseError, FileNotFoundError) as error:
        report.error("invalid-svg", f"{relative} is not valid XML: {error}", relative)
        return
    if tree.getroot().tag.split("}")[-1] != "svg":
        report.error("invalid-svg", f"{relative} root element must be svg.", relative)


def scan_placeholders(root: Path, report: Report) -> None:
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in SCAN_SUFFIXES:
            continue
        if EXCLUDED_PARTS.intersection(path.relative_to(root).parts):
            continue
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        fence: str | None = None
        for index, line in enumerate(lines):
            stripped = line.strip()
            if fence is None:
                match = re.match(r"^(```+|~~~+)", stripped)
                if match:
                    fence = match.group(1)[0]
                    continue
                check = re.sub(r"`[^`]*`", "", line)
                if PLACEHOLDER_RE.search(check):
                    report.error(
                        "placeholder",
                        "Placeholder text is not allowed in package files.",
                        str(path.relative_to(root)),
                    )
                continue
            if stripped.startswith(fence * 3):
                fence = None


def validate_plugin(root: Path, strict: bool) -> Report:
    report = Report()
    check_required_files(root, report)
    check_root_plugin(root, report)
    check_claude_plugin(root, report)
    check_codex_plugin(root, report)
    check_cursor_plugin(root, report)
    check_marketplaces(root, report)
    check_skill(root, report)
    check_openai_yaml(root, report)
    check_commands(root, report)
    check_docs(root, report)
    check_svg(root, "assets/icon.svg", report)
    check_svg(root, "assets/logo.svg", report)
    scan_placeholders(root, report)
    if strict:
        for issue in report.warnings:
            report.issues.append(Issue("error", "strict-warning", issue.message, issue.path))
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the legacy-strangler-guide plugin.")
    parser.add_argument("root", nargs="?", default=".", help="Plugin root directory.")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable output.")
    args = parser.parse_args(argv)
    report = validate_plugin(Path(args.root), args.strict)
    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        for issue in report.issues:
            label = "ERROR" if issue.severity == "error" else "WARNING"
            print(f"[{label}] {issue.code}: {issue.message} ({issue.path})")
        verdict = "FAIL" if report.errors else "PASS"
        print(
            f"{verdict}: plugin version {VERSION}, "
            f"{len(report.errors)} errors, {len(report.warnings)} warnings."
        )
    if report.errors:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
