"""The .env loader (WP 2).

Nothing but these entry points reads .env, so the rules it follows are the
rules an agent process gets: real environment wins, empty values are not
values, and parsing never reaches the shell.
"""

from __future__ import annotations

import pytest
from netops_common import env


@pytest.fixture
def env_file(tmp_path):
    def write(text: str):
        path = tmp_path / ".env"
        path.write_text(text)
        return path

    return write


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------


def test_parses_plain_pairs(env_file):
    path = env_file("A=1\nB=two\n")
    assert env.parse_env_file(path) == {"A": "1", "B": "two"}


def test_skips_comments_and_blank_lines(env_file):
    path = env_file("# a comment\n\nA=1\n   # indented comment\n")
    assert env.parse_env_file(path) == {"A": "1"}


def test_accepts_an_export_prefix(env_file):
    """A developer who pasted the file from a shell snippet still gets it."""
    path = env_file("export A=1\n")
    assert env.parse_env_file(path) == {"A": "1"}


def test_strips_matching_quotes(env_file):
    path = env_file("A='1'\nB=\"two\"\nC='mismatched\"\n")
    parsed = env.parse_env_file(path)
    assert parsed["A"] == "1"
    assert parsed["B"] == "two"
    assert parsed["C"] == "'mismatched\""


def test_keeps_a_value_containing_equals(env_file):
    """Base64 and URLs carry '='. Partition on the first one only."""
    path = env_file("A=aGVsbG8=\nB=http://127.0.0.1:46357?x=1\n")
    parsed = env.parse_env_file(path)
    assert parsed["A"] == "aGVsbG8="
    assert parsed["B"] == "http://127.0.0.1:46357?x=1"


def test_missing_file_is_empty_not_an_error(tmp_path):
    assert env.parse_env_file(tmp_path / "nope") == {}


def test_does_not_interpolate(env_file):
    """It is not a shell. A '$' is a character, not an expansion."""
    path = env_file("A=$HOME\n")
    assert env.parse_env_file(path) == {"A": "$HOME"}


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------


def test_load_sets_and_reports_names(env_file, monkeypatch):
    monkeypatch.delenv("NETOPS_TEST_A", raising=False)
    path = env_file("NETOPS_TEST_A=1\n")
    assert env.load_env_file(path) == ["NETOPS_TEST_A"]
    import os

    assert os.environ["NETOPS_TEST_A"] == "1"


def test_real_environment_wins(env_file, monkeypatch):
    """compose, systemd and CI set real variables. .env never overrules one."""
    monkeypatch.setenv("NETOPS_TEST_A", "from-environment")
    path = env_file("NETOPS_TEST_A=from-file\n")
    assert env.load_env_file(path) == []
    import os

    assert os.environ["NETOPS_TEST_A"] == "from-environment"


def test_override_is_opt_in(env_file, monkeypatch):
    monkeypatch.setenv("NETOPS_TEST_A", "from-environment")
    path = env_file("NETOPS_TEST_A=from-file\n")
    assert env.load_env_file(path, override=True) == ["NETOPS_TEST_A"]
    import os

    assert os.environ["NETOPS_TEST_A"] == "from-file"


def test_empty_values_are_skipped(env_file, monkeypatch):
    """.env.example ships keys with no value. An empty string would mask the
    'not set' error that names the missing key."""
    monkeypatch.delenv("NETOPS_TEST_EMPTY", raising=False)
    path = env_file("NETOPS_TEST_EMPTY=\n")
    assert env.load_env_file(path) == []
    import os

    assert "NETOPS_TEST_EMPTY" not in os.environ


# --------------------------------------------------------------------------
# Which file
# --------------------------------------------------------------------------


def test_path_argument_wins(tmp_path, monkeypatch):
    monkeypatch.setenv(env.ENV_FILE_VAR, str(tmp_path / "from-var"))
    assert env.env_file_path(tmp_path / "explicit") == tmp_path / "explicit"


def test_env_var_overrides_the_repo_file(tmp_path, monkeypatch):
    monkeypatch.setenv(env.ENV_FILE_VAR, str(tmp_path / "from-var"))
    assert env.env_file_path() == tmp_path / "from-var"


def test_defaults_to_the_repo_root(monkeypatch):
    """Found from the module, not the working directory, so an agent started
    from anywhere reads the same file."""
    monkeypatch.delenv(env.ENV_FILE_VAR, raising=False)
    assert env.env_file_path() == env.REPO_ROOT / ".env"
    assert (env.REPO_ROOT / "interfaces" / "contract.yaml").exists()
