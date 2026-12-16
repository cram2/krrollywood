"""
The environment variables the package reads.
"""

from __future__ import annotations

import os
from enum import StrEnum
from pathlib import Path


class EnvironmentVariable(StrEnum):
    """
    The environment variables the package reads.
    """

    CACHE_ROOT = "KRROLLYWOOD_CACHE"
    """
    Where the video keeps what it computed.
    """

    FONT_DIRECTORIES = "KRROLLYWOOD_FONTS"
    """
    The directories searched for font files before the default ones, separated as
    the operating system separates the directories of a search path (``:`` on Linux).
    """

    def directories(self) -> tuple[Path, ...]:
        """
        :return: The directories the variable lists, none when it is not set.
        """
        listed = os.environ.get(self, "")
        return tuple(Path(entry) for entry in listed.split(os.pathsep) if entry)
