"""Phase 0 check: the skill's doctor with --guard and the smoke command, runnable from any shell.

    python -X utf8 tools/doctor_check.py

The smoke command here boots the original dump, so the check holds before any build exists."""
import os
import subprocess
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from skill import SCRIPTS  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SMOKE = ('python -X utf8 "$(python tools/skill.py)/scripts/emu.py" "rom/Tactical Guild (Japan).nds" '
         '--out work/qa/smoke --route tools/routes/boot.txt --smoke')

if __name__ == "__main__":
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "doctor.py"), REPO,
                             "--guard", "--smoke", SMOKE], cwd=REPO).returncode)
