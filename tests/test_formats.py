"""Phase 1 formats: scenario roundtrip, table layouts, graphics survey. Skipped without the ROM."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not list((ROOT / "rom").glob("*.nds")), reason="no ROM in rom/")
def test_recon_check():
    r = subprocess.run([sys.executable, "-X", "utf8", "tools/recon_check.py"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
