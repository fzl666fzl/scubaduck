from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest


def test_frontend_history_helpers_with_node():
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js is not installed; skipping frontend helper tests.")

    test_file = Path("tests/js/history.test.js")
    result = subprocess.run(
        [node, "--test", str(test_file)],
        check=False,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
