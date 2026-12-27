# SPDX-License-Identifier: GPL-3.0-or-later
"""The move-handle guides (Up to, Place, Orient, World axes) act on chosen sketch
curves: replayed in a real IngeTrazo window (skipped without its sources)."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

SRC = os.environ.get("INGETRAZO_SRC") or str(Path(__file__).resolve().parents[2] / "ingetrazo-666")


@pytest.mark.skipif(not (Path(SRC) / "main.py").exists(), reason="IngeTrazo sources not found")
def test_guides_on_sketch_curves():
    tool = Path(__file__).resolve().parents[1] / "tools" / "check_guides_curves.py"
    env = dict(os.environ, INGETRAZO_SRC=SRC, QT_QPA_PLATFORM="offscreen")
    r = subprocess.run([sys.executable, str(tool)], env=env, capture_output=True, text=True,
                       timeout=300)
    assert "ALL OK" in r.stdout, r.stdout[-3000:] + r.stderr[-3000:]
