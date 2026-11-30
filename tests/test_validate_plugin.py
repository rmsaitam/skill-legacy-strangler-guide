from __future__ import annotations

import json
from pathlib import Path

import validate_plugin as vp


def rewrite(root: Path, relative: str, transform) -> None:
    path = root / relative
    path.write_text(transform(path.read_text(encoding="utf-8")), encoding="utf-8")


def write_json(root: Path, relative: str, data: object) -> None:
    (root / relative).write_text(json.dumps(data, indent=2), encoding="utf-8")


def test_real_plugin_passes(plugin_root: Path) -> None:
    report = vp.validate_plugin(plugin_root, False)
    assert report.errors == []
    assert report.warnings == []


def test_missing_required_file(plugin_root: Path) -> None:
    (plugin_root / "commands" / "legacy-strangler-guide-apply.md").unlink()
    report = vp.validate_plugin(plugin_root, False)
    assert any(issue.code == "missing-file" for issue in report.errors)


def test_duplicate_json_key(plugin_root: Path) -> None:
    (plugin_root / "plugin.json").write_text(
        '{"name": "legacy-strangler-guide", "name": "other", "description": "x"}',
        encoding="utf-8",
    )
    report = vp.validate_plugin(plugin_root, False)
    assert any(issue.code == "invalid-json" for issue in report.errors)


def test_root_plugin_extra_key(plugin_root: Path) -> None:
    write_json(
        plugin_root,
        "plugin.json",
        {"name": vp.PLUGIN_NAME, "description": "valid", "version": "0.1.0"},
    )
    report = vp.validate_plugin(plugin_root, False)
    assert any(issue.code == "extra-key" for issue in report.errors)


def test_claude_manifest_errors(plugin_root: Path) -> None:
    data = json.loads((plugin_root / ".claude-plugin" / "plugin.json").read_text())
    data["name"] = "wrong"
    data["version"] = "9.9.9"
    data["license"] = "Apache-2.0"
    data["author"] = {}
    data["homepage"] = "https://example.invalid/other"
    data["keywords"] = []
    write_json(plugin_root, ".claude-plugin/plugin.json", data)
    report = vp.validate_plugin(plugin_root, False)
    codes = {issue.code for issue in report.errors}
    assert {
        "wrong-name",
        "wrong-version",
        "missing-license",
        "missing-author",
        "wrong-repository",
        "missing-keywords",
    }.issubset(codes)


def test_codex_manifest_errors(plugin_root: Path) -> None:
    data = json.loads((plugin_root / ".codex-plugin" / "plugin.json").read_text())
    data["skills"] = "./wrong/"
    data["interface"]["brandColor"] = "teal"
    data["interface"]["composerIcon"] = "./assets/absent.svg"
    data["interface"]["defaultPrompt"] = ["Plan a migration"]
    write_json(plugin_root, ".codex-plugin/plugin.json", data)
    report = vp.validate_plugin(plugin_root, False)
    codes = {issue.code for issue in report.errors}
    assert {"wrong-skills-path", "wrong-brand-color", "missing-asset", "missing-skill-invocation"}.issubset(codes)

    data["interface"] = {}
    write_json(plugin_root, ".codex-plugin/plugin.json", data)
    report = vp.validate_plugin(plugin_root, False)
    assert any(issue.code == "missing-interface-field" for issue in report.errors)


def test_cursor_and_marketplaces(plugin_root: Path) -> None:
    data = json.loads((plugin_root / ".cursor-plugin" / "plugin.json").read_text())
    data["logo"] = "./assets/absent.svg"
    write_json(plugin_root, ".cursor-plugin/plugin.json", data)

    github = json.loads((plugin_root / ".github/plugin/marketplace.json").read_text())
    github["plugins"][0]["version"] = "2.0.0"
    write_json(plugin_root, ".github/plugin/marketplace.json", github)

    agents = json.loads((plugin_root / ".agents/plugins/marketplace.json").read_text())
    agents["source"]["path"] = "../elsewhere"
    write_json(plugin_root, ".agents/plugins/marketplace.json", agents)

    report = vp.validate_plugin(plugin_root, False)
    codes = {issue.code for issue in report.errors}
    assert {"wrong-path", "wrong-version", "wrong-source"}.issubset(codes)


def test_skill_frontmatter_and_links(plugin_root: Path) -> None:
    relative = f"skills/{vp.PLUGIN_NAME}/SKILL.md"

    def transform(text: str) -> str:
        text = text.replace("name: legacy-strangler-guide", "name: wrong", 1)
        text = text.replace("license: MIT", "license: Apache-2.0", 1)
        text = text.replace('version: "0.1.0"', 'version: "9.9.9"', 1)
        text = text.replace("  author: Reginaldo (rmsaitam)\n", "", 1)
        text = text.replace("description: 'Guides", "description: 'Short", 1)
        return text + "\n[Broken](references/absent.md)\n"

    rewrite(plugin_root, relative, transform)
    report = vp.validate_plugin(plugin_root, False)
    codes = {issue.code for issue in report.errors}
    assert {
        "wrong-name",
        "wrong-version",
        "missing-license",
        "missing-author",
        "missing-reference",
    }.issubset(codes)


def test_openai_yaml(plugin_root: Path) -> None:
    rewrite(plugin_root, "agents/openai.yaml", lambda text: "interface:\n  display_name: \"X\"\n")
    report = vp.validate_plugin(plugin_root, False)
    codes = {issue.code for issue in report.errors}
    assert {"missing-openai-field", "missing-skill-invocation"}.issubset(codes)


def test_commands(plugin_root: Path) -> None:
    rewrite(plugin_root, "commands/legacy-strangler-guide.md", lambda text: "# No frontmatter\n")
    report = vp.validate_plugin(plugin_root, False)
    assert any(issue.code == "missing-frontmatter" for issue in report.errors)

    rewrite(
        plugin_root,
        "commands/legacy-strangler-guide-validate.md",
        lambda text: text.replace("--strict", "strict-mode", 1),
    )
    report = vp.validate_plugin(plugin_root, False)
    assert any(issue.code == "missing-command-content" for issue in report.errors)


def test_docs(plugin_root: Path) -> None:
    rewrite(plugin_root, "README.md", lambda text: text.replace("STRANGLER-PLAN.md", "PLAN"))
    rewrite(plugin_root, "LICENSE", lambda text: "Not an MIT license")
    rewrite(plugin_root, "Makefile", lambda text: text.replace("coverage:", "cov:", 1))
    rewrite(plugin_root, ".github/workflows/ci.yml", lambda text: text.replace("validate_plugin.py", "other.py", 1))
    rewrite(plugin_root, ".gitignore", lambda text: text.replace(".env", "", 1))
    rewrite(
        plugin_root,
        "pyproject.toml",
        lambda text: text.replace('source = ["skills/legacy-strangler-guide/scripts", "scripts"]', "source = []", 1),
    )
    report = vp.validate_plugin(plugin_root, False)
    codes = {issue.code for issue in report.errors}
    assert {
        "missing-readme-content",
        "invalid-license",
        "missing-make-target",
        "missing-ci-step",
        "missing-gitignore",
        "missing-coverage-config",
    }.issubset(codes)


def test_invalid_svg(plugin_root: Path) -> None:
    rewrite(plugin_root, "assets/icon.svg", lambda text: "<not-svg></not-svg>")
    report = vp.validate_plugin(plugin_root, False)
    assert any(issue.code == "invalid-svg" for issue in report.errors)

    rewrite(plugin_root, "assets/logo.svg", lambda text: "<svg><broken></svg>")
    report = vp.validate_plugin(plugin_root, False)
    assert any(issue.code == "invalid-svg" for issue in report.errors)


def test_scan_placeholders(plugin_root: Path) -> None:
    rewrite(plugin_root, "README.md", lambda text: "TODO fix this\n" + text)
    report = vp.validate_plugin(plugin_root, False)
    assert any(issue.code == "placeholder" for issue in report.errors)


def test_helpers(plugin_root: Path) -> None:
    assert vp.parse_frontmatter("no frontmatter") is None
    missing = vp.Report()
    assert vp.read_text(plugin_root, "absent.md", missing) == ""
    assert vp.load_json(plugin_root, "absent.json", missing) == {}
    loaded = vp.Report()
    assert vp.load_json(plugin_root, "plugin.json", loaded)["name"] == vp.PLUGIN_NAME
    report = vp.Report()
    report.error("code", "message", "path")
    report.warning("warn", "message", "path")
    assert len(report.errors) == 1
    assert len(report.warnings) == 1
    assert report.to_dict()["status"] == "fail"


def test_cli_json_and_strict(plugin_root: Path, capsys) -> None:
    assert vp.main([str(plugin_root), "--strict", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "pass"
    assert payload["errors"] == 0

    rewrite(plugin_root, "README.md", lambda text: text + "\nTODO later\n")
    assert vp.main([str(plugin_root)]) == 1
    assert "FAIL:" in capsys.readouterr().out
