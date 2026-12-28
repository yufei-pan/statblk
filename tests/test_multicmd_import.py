import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("installed_version, uses_installed", [
    ("1.87", True),
    ("1.100", True),   # float('1.100') == 1.1 would wrongly reject it
    ("2.0", True),
    ("1.86", False),   # older than the embedded copy, and what statblk 1.74 and 1.75 embedded
    ("1.85", False),   # what statblk 1.73 embedded
    ("1.83", False),   # what statblk 1.69 to 1.72 embedded
    ("1.80", False),   # what cas-toolbox 2026.51.1 pins
    ("1.75", False),   # what statblk 1.68 embedded
    ("1.70", False),   # what statblk 1.65 to 1.67 embedded
    ("1.61", False),   # what statblk 1.61 embedded
    ("1.9", False),    # minor 9 < 87, though float('1.9') > 1.87
    ("garbage", False),
    (None, False),     # module without a version attribute
])
def test_installed_multicmd_used_only_if_not_older_than_embedded(tmp_path, installed_version, uses_installed):
    fake = "INSTALLED = True\n"
    if installed_version is not None:
        fake += f"version = {installed_version!r}\n"
    (tmp_path / "multiCMD.py").write_text(fake)
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(tmp_path), str(ROOT)]))
    out = subprocess.run(
        [sys.executable, "-c",
         "import statblk; print(getattr(statblk.multiCMD, 'INSTALLED', False), statblk.multiCMD.version)"],
        cwd=tmp_path, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, check=True,
    ).stdout.split()
    assert out[0] == str(uses_installed)
    if not uses_installed:
        assert out[1] == "1.87"  # the embedded copy


def test_embedded_multicmd_is_used_when_the_installed_one_fails_to_import(tmp_path):
    # Any failure, not only ImportError: a half-upgraded install must not stop the tool.
    (tmp_path / "multiCMD.py").write_text("raise RuntimeError('broken install')\n")
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(tmp_path), str(ROOT)]))
    out = subprocess.run(
        [sys.executable, "-c", "import statblk; print(statblk.multiCMD.version)"],
        cwd=tmp_path, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, check=True,
    ).stdout.split()
    assert out == ["1.87"]
