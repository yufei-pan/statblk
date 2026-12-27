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
def _the_hosts_device_numbers_are_not_the_tests(request, monkeypatch):
    """A test's mountinfo has numbers like 8:1, which the machine that runs the tests may have too: /sys/dev/block is
    empty for them, so a mount belongs to its source's name unless a test gives its own (test_mount_devices.py). So are
    /sys/fs/btrfs and /sys/fs/ext4, which a container has from its host."""
    if request.node.get_closest_marker("live") or request.node.get_closest_marker("live_strict"):
        return
    import statblk
    monkeypatch.setattr(statblk, "SYS_DEV_BLOCK", "/nonexistent/sys/dev/block", raising=False)
    monkeypatch.setattr(statblk, "SYS_FS_BTRFS", "/nonexistent/sys/fs/btrfs", raising=False)
    monkeypatch.setattr(statblk, "SYS_FS_EXT4", "/nonexistent/sys/fs/ext4", raising=False)


@pytest.fixture(autouse=True)
def _no_terminal_width_from_the_environment(monkeypatch):
    """A COLUMNS in the environment of the test run would cut the tables (and widen their headings) that a test reads whole."""
    monkeypatch.delenv("COLUMNS", raising=False)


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
