import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True)
def _smartctl_call_through_a_faked_run_command(monkeypatch):
    """statblk starts every smartctl of a refresh in one multiCMD.run_commands call (1.68); a test that fakes
    multiCMD.run_command fakes the commands of that call too, one by one. Unfaked, the real one runs (test_sudo.py)."""
    import statblk
    real_run_command, real_run_commands = statblk.multiCMD.run_command, statblk.multiCMD.run_commands

    def run_commands(commands, *args, **kwargs):
        if statblk.multiCMD.run_command is real_run_command:
            return real_run_commands(commands, *args, **kwargs)
        return [statblk.multiCMD.run_command(command, *args, **kwargs) for command in commands]

    monkeypatch.setattr(statblk.multiCMD, "run_commands", run_commands)


@pytest.fixture(autouse=True)
def _no_stopped_smartctl_recorded():
    """The disks an end-of-refresh stop stopped a smartctl of are kept for the next refresh (statblk._STOPPED_SMARTCTL):
    none from an earlier test."""
    import statblk
    statblk._STOPPED_SMARTCTL.clear()
    yield
    statblk._STOPPED_SMARTCTL.clear()


@pytest.fixture
def clock(monkeypatch):
    """statblk's clock, as a FakeClock the test moves (see fakes.py): time() 1000.0 at the start, monotonic() 400.0."""
    import statblk
    from fakes import FakeClock
    fake = FakeClock()
    monkeypatch.setattr(statblk, "time", fake)
    return fake


def pytest_configure(config):
    config.addinivalue_line("markers", "live: soft smoke against real host")
    config.addinivalue_line("markers", "live_strict: strict df/lsblk comparisons")


def skip_unless_linux_block():
    if sys.platform != "linux":
        pytest.skip("Linux only")
    if not Path("/sys/class/block").is_dir():
        pytest.skip("no /sys/class/block")


def skip_unless_df_lsblk():
    import shutil
    if not shutil.which("df") or not shutil.which("lsblk"):
        pytest.skip("df/lsblk required")
