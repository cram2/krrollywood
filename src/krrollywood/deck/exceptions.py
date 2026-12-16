"""
The errors raised while describing or rendering a deck.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from krrood.exceptions import DataclassException

# %% pictures


@dataclass(kw_only=True)
class UnsizedPicture(DataclassException):
    """
    Raised when a picture is given neither a width nor a height.
    """

    path: Path
    """
    The image file of the picture.
    """

    def error_message(self) -> str:
        return f"The picture of {self.path} has neither a width nor a height."

    def suggest_correction(self) -> str:
        return (
            "Give the width, the height or both; a missing one keeps the aspect ratio."
        )
