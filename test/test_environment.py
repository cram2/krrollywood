"""
Tests for :mod:`krrollywood.environment`: the environment variables the package reads.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from krrollywood.environment import EnvironmentVariable


def test_a_variable_lists_directories_in_order(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    The directories are separated as a search path separates them; empty entries are
    left out.
    """
    monkeypatch.setenv(
        EnvironmentVariable.FONT_DIRECTORIES, os.pathsep.join(["/a", "", "/b"])
    )
    assert EnvironmentVariable.FONT_DIRECTORIES.directories() == (
        Path("/a"),
        Path("/b"),
    )


def test_an_unset_variable_lists_no_directories(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Without the variable, no directory is listed.
    """
    monkeypatch.delenv(EnvironmentVariable.FONT_DIRECTORIES, raising=False)
    assert EnvironmentVariable.FONT_DIRECTORIES.directories() == ()
