import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import statblk

ROOT = Path(statblk.__file__).resolve().parent


def test_watch_flag_and_trailing_int(monkeypatch):
    calls = []

    def fake_gdi(**kwargs):
        calls.append(kwargs.get("filter_patterns"))
        return [["NAME"], ["sda"]]

    sleeps = []

    monkeypatch.setattr(statblk, "get_drives_info", fake_gdi)
    monkeypatch.setattr(statblk.multiCMD, "set_sudo", lambda x: None)
    monkeypatch.setattr(statblk.multiCMD, "pretty_format_table", lambda r, **k: "TABLE")
    monkeypatch.setattr(statblk.time, "sleep", lambda s: sleeps.append(s) or (_ for _ in ()).throw(KeyboardInterrupt()))

    monkeypatch.setattr(statblk.sys, "argv", ["statblk", "-w", "5", "sda"])
    statblk.main()
    assert sleeps == [5]
    assert calls[0] == ["sda"]

    sleeps.clear()
    calls.clear()
    monkeypatch.setattr(statblk.sys, "argv", ["statblk", "sda", "3"])
    monkeypatch.setattr(statblk.time, "sleep", lambda s: sleeps.append(s) or (_ for _ in ()).throw(KeyboardInterrupt()))
    statblk.main()
    assert sleeps == [3]
    assert calls[0] == ["sda"]


def test_watch_flag_wins_over_trailing(monkeypatch):
    sleeps = []
    monkeypatch.setattr(statblk, "get_drives_info", lambda **k: [["NAME"], ["x"]])
    monkeypatch.setattr(statblk.multiCMD, "set_sudo", lambda x: None)
    monkeypatch.setattr(statblk.multiCMD, "pretty_format_table", lambda r, **k: "T")
    monkeypatch.setattr(statblk.time, "sleep", lambda s: sleeps.append(s) or (_ for _ in ()).throw(KeyboardInterrupt()))
    monkeypatch.setattr(statblk.sys, "argv", ["statblk", "-w", "5", "sda", "9"])
    statblk.main()
    assert sleeps == [5]


def test_trailing_zero_is_not_watch(monkeypatch):
    sleeps = []
    patterns = []

    def fake_gdi(**kwargs):
        patterns.append(kwargs.get("filter_patterns"))
        return [["NAME"], ["nvme0"]]

    monkeypatch.setattr(statblk, "get_drives_info", fake_gdi)
    monkeypatch.setattr(statblk.multiCMD, "set_sudo", lambda x: None)
    monkeypatch.setattr(statblk.multiCMD, "pretty_format_table", lambda r, **k: "T")
    monkeypatch.setattr(statblk.time, "sleep", lambda s: sleeps.append(s))
    monkeypatch.setattr(statblk.sys, "argv", ["statblk", "nvme0", "0"])
    statblk.main()
    assert sleeps == []
    assert patterns[0] == ["nvme0"]


def test_version(monkeypatch, capsys):
    monkeypatch.setattr(statblk.sys, "argv", ["statblk", "-V"])
    with pytest.raises(SystemExit) as ei:
        statblk.main()
    assert ei.value.code == 0
    assert statblk.version in capsys.readouterr().out


def test_json_output(monkeypatch, capsys):
    monkeypatch.setattr(statblk, "get_drives_info", lambda **k: [["NAME"], ["sda"]])
    monkeypatch.setattr(statblk.multiCMD, "set_sudo", lambda x: None)
    monkeypatch.setattr(statblk.sys, "argv", ["statblk", "-j"])
    statblk.main()
    data = json.loads(capsys.readouterr().out)
    assert data[0] == ["NAME"]


def _sleep_once_then_interrupt():
    calls = []

    def sleep(s):
        calls.append(s)
        if len(calls) > 1:
            raise KeyboardInterrupt()

    return sleep


@pytest.mark.parametrize("darwin, argv, expected", [
    (False, ["statblk", "-w", "1"], [False, True]),  # Linux: auto-enable after first refresh
    (False, ["statblk", "1"], [False, True]),  # trailing interval is not a pattern
    (True, ["statblk", "-w", "1"], [False, True]),  # macOS too: get_drives_info drops nothing for it there
    (False, ["statblk", "-w", "1", "sda"], [False, False]),  # named devices stay on screen
    (False, ["statblk", "sda", "1"], [False, False]),
    (False, ["statblk", "-w", "1", "-A", "sda"], [True, True]),  # explicit -A still applies
])
def test_watch_auto_active_only(monkeypatch, darwin, argv, expected):
    seen = []

    def fake_gdi(**kwargs):
        seen.append(kwargs["active_only"])
        return [["NAME"], ["disk0"]]

    monkeypatch.setattr(statblk, "IS_DARWIN", darwin)
    monkeypatch.setattr(statblk, "get_drives_info", fake_gdi)
    monkeypatch.setattr(statblk.multiCMD, "set_sudo", lambda x: None)
    monkeypatch.setattr(statblk.multiCMD, "pretty_format_table", lambda r, **k: "T")
    monkeypatch.setattr(statblk.time, "sleep", _sleep_once_then_interrupt())
    monkeypatch.setattr(statblk.sys, "argv", argv)
    statblk.main()
    assert seen == expected


def _patch_main_basics(monkeypatch, gdi):
    monkeypatch.setattr(statblk, "get_drives_info", gdi)
    monkeypatch.setattr(statblk.multiCMD, "set_sudo", lambda x: None)
    monkeypatch.setattr(statblk.multiCMD, "pretty_format_table", lambda r, **k: "T")


def test_ctrl_c_during_refresh_exits_130(monkeypatch):
    def interrupted_gdi(**kwargs):
        raise KeyboardInterrupt()

    _patch_main_basics(monkeypatch, interrupted_gdi)
    monkeypatch.setattr(statblk.sys, "argv", ["statblk", "-w", "1"])
    assert statblk.main() == 130


def test_ctrl_c_before_the_first_refresh_exits_130(monkeypatch):
    # Up to 1.73 a traceback, and on Python 3.6 exit 1.
    def interrupted(self, *a, **k):
        raise KeyboardInterrupt()

    monkeypatch.setattr(statblk.argparse.ArgumentParser, "parse_args", interrupted)
    monkeypatch.setattr(statblk.sys, "argv", ["statblk", "--check"])
    try:
        code = statblk.main()
    except KeyboardInterrupt:  # would end the whole pytest run, not this test alone
        pytest.fail("a traceback")
    assert code == 130


def test_ctrl_c_during_sleep_exits_130(monkeypatch):
    _patch_main_basics(monkeypatch, lambda **k: [["NAME"]])
    monkeypatch.setattr(statblk.time, "sleep", lambda s: (_ for _ in ()).throw(KeyboardInterrupt()))
    monkeypatch.setattr(statblk.sys, "argv", ["statblk", "-w", "1"])
    assert statblk.main() == 130


def test_single_run_returns_success(monkeypatch):
    _patch_main_basics(monkeypatch, lambda **k: [["NAME"]])
    monkeypatch.setattr(statblk.sys, "argv", ["statblk"])
    assert not statblk.main()


class _ClosedPipe:
    def isatty(self):
        return False

    def write(self, _s):
        raise BrokenPipeError()

    def flush(self):
        raise BrokenPipeError()

    def fileno(self):
        raise OSError("no fd")


def test_broken_pipe_exits_quietly(monkeypatch):
    _patch_main_basics(monkeypatch, lambda **k: [["NAME"]])
    monkeypatch.setattr(statblk.sys, "stdout", _ClosedPipe())
    monkeypatch.setattr(statblk.sys, "argv", ["statblk"])
    assert statblk.main() == 141


def test_json_objects_output(monkeypatch, capsys):
    seen = {}

    def fake_gdi(**kwargs):
        seen.update(kwargs)
        return [
            ["NAME", "SIZE", "FSUSE%", "READ", "WRITE", "MOUNTPOINT"],
            ["sda1", "1000", "35%", "512", "0", "/data"],
            ["sda2", "2000", "", "", "", ""],
            ["host:/export", "", "TIMEOUT", "", "", "/mnt/gone"],
        ]

    _patch_main_basics(monkeypatch, fake_gdi)
    monkeypatch.setattr(statblk.sys, "argv", ["statblk", "-J"])
    statblk.main()
    assert seen["print_bytes"] is True  # raw byte counts regardless of -b
    assert json.loads(capsys.readouterr().out) == [
        {"NAME": "sda1", "SIZE": 1000, "FSUSE%": 35, "READ": 512, "WRITE": 0, "MOUNTPOINT": "/data"},
        {"NAME": "sda2", "SIZE": 2000, "FSUSE%": None, "READ": None, "WRITE": None, "MOUNTPOINT": ""},
        {"NAME": "host:/export", "SIZE": None, "FSUSE%": None, "READ": None, "WRITE": None, "MOUNTPOINT": "/mnt/gone"},
    ]


HOSTILE_ROWS = [
    ["NAME", "LABEL", "MOUNTPOINT"],
    # A USB stick label / mount path can carry terminal control sequences.
    ["sdz1", "\x1b]0;pwned\x07\x1b[2J", "/mnt/a\nb‮"],
]


def test_table_output_escapes_control_characters(monkeypatch, capsys):
    real_table = statblk.multiCMD.pretty_format_table
    _patch_main_basics(monkeypatch, lambda **k: [list(r) for r in HOSTILE_ROWS])
    monkeypatch.setattr(statblk.multiCMD, "pretty_format_table", real_table)
    monkeypatch.setattr(statblk.sys, "argv", ["statblk"])
    statblk.main()
    out = capsys.readouterr().out
    assert not any(c in out for c in "\x1b\x07‮")
    assert "\\x1b]0;pwned\\x07\\x1b[2J" in out
    assert "/mnt/a\\x0ab\\u202e" in out


def test_json_output_keeps_values_but_no_raw_control_characters(monkeypatch, capsys):
    _patch_main_basics(monkeypatch, lambda **k: [list(r) for r in HOSTILE_ROWS])
    monkeypatch.setattr(statblk.sys, "argv", ["statblk", "-j"])
    statblk.main()
    out = capsys.readouterr().out
    assert "\x1b" not in out
    assert json.loads(out)[1] == HOSTILE_ROWS[1]


SPARSE_ROWS = [
    ["NAME", "SMART", "LABEL", "MOUNTPOINT"],
    ["sda1", "OK", "", "/data"],
    ["sda2", "OK", "", ""],
]


def _captured_table(monkeypatch, argv, rows=SPARSE_ROWS):
    tables = []
    _patch_main_basics(monkeypatch, lambda **k: [list(r) for r in rows])
    monkeypatch.setattr(statblk.multiCMD, "pretty_format_table", lambda r, **k: tables.append(r) or "T")
    monkeypatch.setattr(statblk.sys, "argv", argv)
    statblk.main()
    return tables[0]


def test_table_hides_empty_columns_by_default(monkeypatch):
    assert _captured_table(monkeypatch, ["statblk"]) == [
        ["NAME", "SMART", "MOUNTPOINT"],
        ["sda1", "OK", "/data"],
        ["sda2", "OK", ""],
    ]


def test_table_hides_empty_columns_with_exclude(monkeypatch):
    assert _captured_table(monkeypatch, ["statblk", "-x", "SMART"])[0] == ["NAME", "SMART", "MOUNTPOINT"]


@pytest.mark.parametrize("argv", [
    ["statblk", "--show_empty_columns"],
    ["statblk", "-o", "NAME,SMART,LABEL,MOUNTPOINT"],  # explicitly asked for LABEL
])
def test_table_keeps_empty_columns_when_asked(monkeypatch, argv):
    assert _captured_table(monkeypatch, argv) == SPARSE_ROWS


def test_table_keeps_header_when_no_rows(monkeypatch):
    assert _captured_table(monkeypatch, ["statblk"], rows=[SPARSE_ROWS[0]]) == [SPARSE_ROWS[0]]


@pytest.mark.parametrize("flag", ["-j", "-J"])
def test_json_keeps_empty_columns(monkeypatch, capsys, flag):
    _patch_main_basics(monkeypatch, lambda **k: [list(r) for r in SPARSE_ROWS])
    monkeypatch.setattr(statblk.sys, "argv", ["statblk", flag])
    statblk.main()
    data = json.loads(capsys.readouterr().out)
    assert "LABEL" in data[0]  # header row for -j, first object's keys for -J


@pytest.mark.parametrize("argv, expected", [
    (["statblk"], False),
    (["statblk", "--show_squashfs"], True),
])
def test_show_squashfs_flag_passed_through(monkeypatch, argv, expected):
    seen = {}
    _patch_main_basics(monkeypatch, lambda **k: seen.update(k) or [["NAME"]])
    monkeypatch.setattr(statblk.sys, "argv", argv)
    statblk.main()
    assert seen["show_squashfs"] is expected


def test_help_and_readme_say_timeout_zero_means_no_limit():
    help_text = subprocess.run(
        [sys.executable, str(ROOT / "statblk.py"), "--help"],
        stdout=subprocess.PIPE, universal_newlines=True, check=True,
    ).stdout
    assert "0: no limit" in " ".join(help_text.split())
    timeout_row = next(line for line in (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
                       if line.startswith("| `-t`, `--timeout`"))
    assert "0: no limit" in timeout_row


def test_help_and_readme_say_at_t_0_another_smartctl_over_60_s_reads_timeout():
    # 1.72's counted-as-stuck age at -t 0 (STUCK_AGE_WITH_NO_TIMEOUT), where there is no --timeout to tell by: a healthy
    # disk reads TIMEOUT (and --check exits 1) while another smartctl of root's or yours has run on it over that long
    clause = "a disk reads TIMEOUT while another smartctl of root's or yours has run on it over %d s" % statblk.STUCK_AGE_WITH_NO_TIMEOUT
    help_text = subprocess.run(
        [sys.executable, str(ROOT / "statblk.py"), "--help"],
        stdout=subprocess.PIPE, universal_newlines=True, check=True,
    ).stdout
    assert clause in " ".join(help_text.split())
    timeout_row = next(line for line in (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
                       if line.startswith("| `-t`, `--timeout`"))
    assert clause.replace("TIMEOUT", "`TIMEOUT`") in timeout_row


def test_check_help_says_what_a_healthy_json_check_prints():
    # A healthy --check prints the header row with -j and [] with -J (test_check.py, test_check_json_when_healthy).
    help_text = " ".join(subprocess.run(
        [sys.executable, str(ROOT / "statblk.py"), "--help"],
        stdout=subprocess.PIPE, universal_newlines=True, check=True,
    ).stdout.split())
    assert "-j: the header row, -J: []" in help_text
    assert "print the rows that need attention, and exit 1 if one has a problem" in help_text


def test_help_says_when_check_judges_nothing_and_what_starts_a_rate_over():
    help_text = " ".join(subprocess.run(  # one line per option: no wrap inside "since-boot"
        [sys.executable, str(ROOT / "statblk.py"), "--help"], env=dict(os.environ, COLUMNS="10000"),
        stdout=subprocess.PIPE, universal_newlines=True, check=True,
    ).stdout.split())
    assert ("or the filters leave no row, or no block device is listed, or no row holds a value in a checked column: "
            "said on stderr") in help_text
    # -D: the path and the name NAME shows (1.65 said "device names" and matched only the path)
    assert "its path, its kernel name and the name NAME shows (/dev/sda1 and sda1;" in help_text
    # a device the table drops keeps its counter; only one /sys/class/block stops listing starts over (the epilog, and -A)
    assert help_text.count("a device that /sys/class/block stops listing for one refresh starts over with its "
                           "since-boot average when it returns") == 2


@pytest.mark.skipif(sys.platform != "darwin", reason="diskutil and mount in the sbin directories are macOS's")
def test_diskutil_and_mount_are_found_under_crons_path():
    # The lookup is made when the module loads, so it needs a fresh interpreter with cron's PATH.
    out = subprocess.run([sys.executable, "-c", "import statblk; print(statblk.DISKUTIL_PATH, statblk.MOUNT_PATH)"],
                         cwd=str(ROOT), env=dict(os.environ, PATH="/usr/bin:/bin"),
                         stdout=subprocess.PIPE, universal_newlines=True, check=True).stdout.split()
    assert out == ["/usr/sbin/diskutil", "/sbin/mount"]


@pytest.mark.parametrize("argv, status", [(["--check", "sd["], 3), (["--check", "-D", "sd["], 3), (["sd["], 2),
                                          (["-w", "1", "sd["], 2)],
                         ids=["check", "check -D", "table", "watch"])
def test_a_pattern_that_is_no_regular_expression_ends_the_run_before_anything_is_read(monkeypatch, capsys, argv, status):
    # 1 is a problem found by --check; up to 1.72 a mistyped pattern exited 1, and without -D only once every disk was read.
    monkeypatch.setattr(statblk, "get_drives_info", lambda **k: pytest.fail("nothing is read"))
    monkeypatch.setattr(statblk.sys, "argv", ["statblk"] + argv)
    with pytest.raises(SystemExit) as ended:
        statblk.main()
    out, err = capsys.readouterr()
    assert (ended.value.code, out) == (status, "")
    assert err.startswith("Invalid filter pattern: ")


_A_WIDE_TABLE = """
import sys
sys.path.insert(0, sys.argv.pop(1))
import statblk
rows = [["NAME", "MODEL", "SERIAL"], ["sda", "M" * 60, "S" * 30 + "END"]]
statblk.get_drives_info = lambda **k: rows
statblk.main()
"""


@pytest.mark.skipif(sys.platform == "win32", reason="needs a pseudo-terminal")
@pytest.mark.parametrize("to, argv, columns, whole", [
    ("pipe", [], {}, True), ("terminal", [], {}, False), ("terminal", ["-R"], {}, True),
    ("pipe", [], {"COLUMNS": "40"}, False),  # `watch statblk`: watch reads a pipe, and says how wide its screen is
], ids=["pipe", "terminal", "terminal -R", "watch"])
def test_a_table_is_cut_to_the_terminals_width_only_on_a_terminal(to, argv, columns, whole):
    # `statblk | grep SERIAL` in a 40-column terminal: stdin is the terminal, and up to 1.72 its width cut the table in the
    # pipe, so grep missed a disk that was there.
    import fcntl
    import pty
    import select
    import struct
    import termios
    try:
        master, slave = pty.openpty()
    except OSError as e:
        pytest.skip(f"no pseudo-terminal here: {e}")
    try:
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 40, 0, 0))
        env = {name: value for name, value in os.environ.items() if name != "COLUMNS"}
        env.update(columns)
        done = subprocess.run([sys.executable, "-c", _A_WIDE_TABLE, str(ROOT)] + argv, stdin=slave, env=env,
                              stdout=subprocess.PIPE if to == "pipe" else slave, stderr=subprocess.PIPE, timeout=60)
        out = done.stdout or b""
        # what the child wrote is there once it has ended (a loaded host may need a moment), and nothing ends the reading:
        # this process has the terminal open too
        while to == "terminal" and select.select([master], [], [], 1 if out else 10)[0]:
            out += os.read(master, 65536)
    finally:
        os.close(master)
        os.close(slave)
    assert done.returncode == 0 and b"sda" in out, done.stderr
    assert (b"S" * 30 + b"END" in out) is whole


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX signals")
def test_a_parent_that_ignores_sigchld_hides_no_failed_command(tmp_path):
    # It is ignored through exec too, and the kernel then drops a command's exit status: without main()'s first line each
    # of these counts as one that answered, and --check calls what it could not read healthy.
    commands = ["mount", "diskutil"] if sys.platform == "darwin" else ["lsblk"]
    for name in commands:
        (tmp_path / name).write_text("#!/bin/sh\nexit 1\n")
        (tmp_path / name).chmod(0o755)
    env = dict(os.environ, PATH=str(tmp_path) + os.pathsep + os.environ.get("PATH", ""))
    ignore = "import os, signal, sys; signal.signal(signal.SIGCHLD, signal.SIG_IGN); os.execv(sys.argv[1], sys.argv[1:])"
    done = subprocess.run([sys.executable, "-c", ignore, sys.executable, str(ROOT / "statblk.py"),
                           "--check", "-x", "SMART", "-t", "30", "."],  # a pattern: any command's answer counts
                          env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=120)
    for name in commands:
        assert statblk.cut_note(name, 30, 1) in done.stderr, done.stderr
    assert done.returncode in (1, 3)  # 1 where this machine has a filesystem over 90%


_A_TABLE = """
import sys
sys.path.insert(0, sys.argv.pop(1))
import json, os
import statblk
rows = json.loads(os.environ.pop("ROWS"))
statblk.get_drives_info = lambda **k: rows
sys.exit(statblk.main())
"""


def _on_a_terminal(rows, argv, out="terminal", err="terminal", columns=80, env=()):
    """main() with these rows, each of its two outputs on a terminal of so many columns or in a pipe: (exit, terminal, pipes)."""
    import fcntl
    import pty
    import select
    import struct
    import termios
    try:
        master, slave = pty.openpty()
    except OSError as e:
        pytest.skip(f"no pseudo-terminal here: {e}")
    try:
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, columns, 0, 0))
        to = {"terminal": slave, "pipe": subprocess.PIPE}
        done = subprocess.run([sys.executable, "-c", _A_TABLE, str(ROOT)] + argv, stdin=slave, stdout=to[out], stderr=to[err],
                              env=dict(os.environ, ROWS=json.dumps(rows), **dict(env)), timeout=60)
        seen = b""
        while "terminal" in (out, err) and select.select([master], [], [], .3 if seen else 3)[0]:
            seen += os.read(master, 65536)
    finally:
        os.close(master)
        os.close(slave)
    return done.returncode, seen.decode(), ((done.stdout or b"") + (done.stderr or b"")).decode()


WHICH_DISK = [  # the default columns of a host with NVMe disks: 80 columns leave each its heading's width
    ["NAME", "FSTYPE", "SIZE", "FSUSE%", "MOUNTPOINT", "SMART", "UUID", "MODEL", "SERIAL", "DISCARD", "READ", "WRITE"],
    ["nvme10n1p2", "xfs", "3.49 TiB", "42%", "/srv/scratch/data", "FAILED!", "0d9a1e5c-3f6b-4d53-9a2e-7a0c1b2d3e4f", "M" * 30, "S" * 20,
     "Yes", "350 MiB/s", "120 MiB/s"],
    ["c" * 90, "xfs", "3.49 TiB", "42%", "/srv", "", "", "", "", "Yes", "350 MiB/s", "120 MiB/s"],  # a Ceph OSD's volume
]


@pytest.mark.skipif(sys.platform == "win32", reason="needs a pseudo-terminal")
def test_a_narrow_terminal_shows_which_disk_it_is_and_what_is_wrong_with_it():
    # Up to 1.73 every column was cut to its heading on 80 columns: `nv..` and `FAI..`.
    _code, table, _ = _on_a_terminal(WHICH_DISK, [])
    lines = table.splitlines()
    assert lines[2].startswith("nvme10n1p2") and "|FAILED!|" in lines[2], table
    assert lines[3].startswith("c" * 30 + "..|"), table  # a name longer than any kernel's gives way


# (two rows: a Mac's pty holds about 1.2 KB, and is read once the program has ended)
TWO_NVME = [["NAME", "FSTYPE", "SIZE", "FSUSE%", "MOUNTPOINT", "SMART", "LABEL", "UUID", "MODEL", "SERIAL", "DISCARD", "READ",
             "WRITE"]] + [
    ["nvme%dn1p1" % n, "xfs", "3.49 TiB", "42%", "/srv/d" + str(n), "OK", "", "0d9a1e5c-3f6b-4d53-9a2e-7a0c1b2d3e4f",
     "SAMSUNG MZQL23T8HCLS-00A07", "S64HNE0T500123", "Yes", "350 MiB/s", "120 MiB/s"] for n in range(2)]
NAMED = "NAME,FSTYPE,SIZE,FSUSE%,MOUNTPOINT,SMART,UUID,MODEL,SERIAL,DISCARD,READ,WRITE"


def _two_nvme(columns, argv, env=(), out="terminal", labelled=False):
    """The header of two NVMe rows as main() prints them on a terminal of so many columns (or in a pipe), and each line."""
    rows = [list(row) for row in TWO_NVME]
    if labelled:  # with a label the table is 6 wider; without one that column is hidden, as it is empty
        for row in rows[1:]:
            row[6] = "data"
    _code, seen, piped = _on_a_terminal(rows, argv, out=out, columns=columns, env=env)
    table = seen if out == "terminal" else piped
    return [name.strip() for name in table.splitlines()[0].split("|")], table.splitlines()


@pytest.mark.skipif(sys.platform == "win32", reason="needs a pseudo-terminal")
@pytest.mark.parametrize("columns, labelled, left_out", [
    (100, False, []),
    (82, False, []),  # 1.73's table was 77 here, with the names cut to `nv..`
    (81, False, ["UUID"]),
    (80, False, ["UUID"]),
    (80, True, ["UUID", "SERIAL"]),
    (69, False, ["UUID", "SERIAL", "MODEL"]),
    (40, False, ["UUID", "SERIAL", "MODEL"]),  # as far as it takes: it wraps still
], ids=["100", "82", "81", "80", "80 with labels", "69", "40"])
def test_a_table_too_wide_for_its_terminal_leaves_out_what_would_say_nothing(columns, labelled, left_out):
    header, lines = _two_nvme(columns, [], labelled=labelled)
    assert [name for name in ("UUID", "MODEL", "SERIAL") if name not in header] == sorted(left_out, key=["UUID", "MODEL", "SERIAL"].index)
    assert lines[2].startswith("nvme0n1p1") and "OK" in lines[2]
    if columns >= 69:
        assert max(len(line) for line in lines) <= columns, lines


@pytest.mark.skipif(sys.platform == "win32", reason="needs a pseudo-terminal")
@pytest.mark.parametrize("argv, out, env, left_out", [
    (["-R"], "terminal", {}, []),
    (["-o", NAMED], "terminal", {}, []),  # asked for by name
    ([], "pipe", {}, []),  # whole
    ([], "pipe", {"COLUMNS": "80"}, ["UUID"]),  # cut as on a terminal (watch), and left out as there
], ids=["-R", "-o", "a pipe", "watch"])
def test_a_column_is_left_out_only_where_the_table_is_cut_to_a_width(argv, out, env, left_out):
    header, _lines = _two_nvme(80, argv, env=env, out=out)
    assert [name for name in ("UUID", "MODEL", "SERIAL") if name not in header] == left_out


@pytest.mark.skipif(sys.platform == "win32", reason="needs a pseudo-terminal")
@pytest.mark.parametrize("argv, err, said", [
    (["nvme3"], "terminal", True), (["-v", "."], "terminal", True), (["nvme3"], "pipe", False),
    (["-D", "nvme3"], "terminal", False), ([], "terminal", False),
], ids=["pattern", "-v", "stderr in a pipe", "-D", "no pattern"])
def test_an_empty_table_says_at_a_terminal_what_a_pattern_is_matched_against(argv, err, said):
    # `statblk -o FSUSE%,MOUNTPOINT nvme3n1p2` printed the two headings and nothing else
    code, seen, piped = _on_a_terminal([["FSUSE%", "MOUNTPOINT"]], argv, out="pipe", err=err)
    assert code == 0 and "FSUSE%" in piped
    assert ("a pattern is matched against the columns shown" in seen + piped) is said


@pytest.mark.skipif(sys.platform == "win32", reason="needs a pseudo-terminal")
def test_a_table_with_a_row_says_nothing_of_patterns():
    code, seen, piped = _on_a_terminal([["NAME"], ["sda"]], ["sda"], out="pipe")
    assert code == 0 and "a pattern is matched" not in seen + piped


@pytest.mark.parametrize("encoding, label", [("ascii", "Donn\\xe9es \\u65e5"), ("latin-1", "Donn\xe9es \\u65e5"),
                                             ("utf-8", "Donn\xe9es \u65e5")])
@pytest.mark.parametrize("check, code", [([], 0), (["--check"], 3)], ids=["table", "--check"])
def test_a_label_that_stdout_cannot_encode_ends_no_run(encoding, label, check, code):
    # Python 3.6 in the C locale (cron on EL8): a traceback, and exit 1, --check's code for a problem
    rows = [["NAME", "LABEL", "SMART"], ["sda1", "Donn\xe9es \u65e5", "UNKNOWN"]]
    done = subprocess.run([sys.executable, "-c", _A_TABLE, str(ROOT)] + check, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          env=dict(os.environ, ROWS=json.dumps(rows), PYTHONIOENCODING=encoding), timeout=60)
    assert (done.returncode, done.stderr) == (code, b"")
    assert label in done.stdout.decode(encoding)
