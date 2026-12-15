"""
Leaves out the tests of the deck library where the ``deck`` extra is not installed.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

DECK_TESTS = Path(__file__).parent / "deck"
"""
The directory of the deck library's tests, whose fixtures import its renderers.
"""

DECK_EXTRA_MODULES = ("pptx", "reportlab", "svglib", "lxml")
"""
The modules the ``deck`` extra installs, which the deck library renders with.
"""


def pytest_ignore_collect(collection_path: Path, config: pytest.Config) -> bool | None:
    """
    :param collection_path: A path pytest is about to collect.
    :param config: The test run's configuration.
    :return: True, leaving the test out, for the deck library's tests where the ``deck``
        extra is not installed; else None, for pytest to decide.
    """
    if collection_path.is_relative_to(DECK_TESTS) and any(
        importlib.util.find_spec(module) is None for module in DECK_EXTRA_MODULES
    ):
        return True
    return None
