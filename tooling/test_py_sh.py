"""tooling/py.sh runs the hook scripts with whichever Python 3 works (Windows may lack python3)."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PY_SH = ROOT / "tooling" / "py.sh"

pytestmark = pytest.mark.skipif(shutil.which("sh") is None, reason="needs a POSIX sh")


def _bin(tmp_path: Path, python3_works: bool) -> dict:
    bindir = tmp_path / "bin"
    bindir.mkdir()
    # Wrapper scripts, not symlinks: Windows needs Developer Mode for symlinks.
    real = f'#!/bin/sh\nexec "{Path(sys.executable).as_posix()}" "$@"\n'
    stub = "#!/bin/sh\necho 'Python was not found' >&2\nexit 9009\n"  # Microsoft Store stub
    for name, body in (("python3", real if python3_works else stub), ("python", real)):
        script = bindir / name
        script.write_text(body, encoding="utf-8", newline="\n")
        script.chmod(0o755)
    return dict(os.environ, PATH=f"{bindir}{os.pathsep}{os.environ['PATH']}")


@pytest.mark.parametrize("python3_works", [True, False])
def test_runs_the_script_with_a_working_python(tmp_path, python3_works):
    script = tmp_path / "s.py"
    script.write_text("import sys; print('ran', sys.argv[1])")
    out = subprocess.run(["sh", str(PY_SH), str(script), "x"], env=_bin(tmp_path, python3_works),
                         capture_output=True, text=True)
    assert out.returncode == 0 and out.stdout.strip() == "ran x"


def test_every_hook_goes_through_py_sh():
    hooks = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    commands = [h["command"] for groups in hooks.values() for g in groups for h in g["hooks"]]
    assert commands and all(c.startswith('sh "$CLAUDE_PROJECT_DIR/tooling/py.sh" ') for c in commands)


def test_py_sh_has_lf_line_endings():
    assert b"\r\n" not in PY_SH.read_bytes()
