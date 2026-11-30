from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL_SCRIPTS = ROOT / "skills" / "legacy-strangler-guide" / "scripts"
PLUGIN_SCRIPTS = ROOT / "scripts"

for path in (SKILL_SCRIPTS, PLUGIN_SCRIPTS):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


@pytest.fixture
def root() -> Path:
    return ROOT


@pytest.fixture
def fixtures() -> Path:
    return ROOT / "tests" / "fixtures"


@pytest.fixture
def valid_plan_text(fixtures: Path) -> str:
    return (fixtures / "valid_strangler_plan.md").read_text(encoding="utf-8")


@pytest.fixture
def plugin_root(tmp_path: Path) -> Path:
    destination = tmp_path / "plugin"
    ignored = shutil.ignore_patterns(
        ".git", ".pytest_cache", "__pycache__", ".venv", ".coverage", "coverage.xml", "htmlcov"
    )
    shutil.copytree(ROOT, destination, ignore=ignored)
    return destination
