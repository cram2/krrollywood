"""
Tests for :mod:`krrollywood.formulas`: formulas compiled with LaTeX into SVG and PNG
files, kept in the cache, and shown on a video slide.
"""

from __future__ import annotations

import shutil
from datetime import timedelta
from pathlib import Path

import numpy as np
import pytest
from krrood_image.color import Color
from PIL import Image

from krrollywood.environment import EnvironmentVariable
from krrollywood.exceptions import FormulaTypesettingFailure, MissingLatexTool
from krrollywood.formulas import FormulaTypesetter, LatexTool
from krrollywood.frame import Resolution
from krrollywood.slides import FormulaSlide
from krrollywood.theme import PredefinedVideoTheme

THEME = PredefinedVideoTheme.NEUTRAL

needs_latex = pytest.mark.skipif(
    shutil.which("latex") is None, reason="needs a TeX installation"
)
"""
Leaves a test out where LaTeX is not installed.
"""


@pytest.fixture
def typesetter(tmp_path: Path) -> FormulaTypesetter:
    """
    A formula typesetter that caches into a fresh directory.
    """
    return FormulaTypesetter(cache_directory=tmp_path / "formulas")


# %% where the typeset formulas are kept


def test_formulas_are_kept_in_the_videos_cache(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """
    Without a directory of its own, the typesetter keeps its formulas in the cache the
    scenes of a video keep theirs in.
    """
    monkeypatch.setenv(EnvironmentVariable.CACHE_ROOT, str(tmp_path))
    assert FormulaTypesetter().cache_directory == tmp_path / "formulas"


def test_a_missing_latex_tool_is_named(
    monkeypatch: pytest.MonkeyPatch, typesetter: FormulaTypesetter
) -> None:
    """
    Without LaTeX on the search path, typesetting names the program it missed.
    """
    monkeypatch.setenv("PATH", "")
    with pytest.raises(MissingLatexTool) as raised:
        typesetter.typeset(latex="x", color=THEME.text)
    assert raised.value.tool == LatexTool.LATEX


# %% typesetting


@needs_latex
class TestFormulaTypesetting:
    """
    Formulas compiled with LaTeX into SVG and PNG files.
    """

    def test_a_formula_may_be_typeset_in_a_colour_of_its_own(
        self, *, typesetter: FormulaTypesetter
    ):
        """
        A formula takes any colour, not only one of a theme.
        """
        red = Color.from_hexadecimal(hexadecimal_color="#FF0000")
        typeset = typesetter.typeset(latex="x", color=red)
        assert typeset.vector_image.is_file()

    def test_vector_and_raster_images_have_the_same_shape(
        self, *, typesetter: FormulaTypesetter
    ):
        """
        The SVG and the PNG show the same formula, so their aspect ratios agree.
        """
        typeset = typesetter.typeset(latex=r"\sum_j x_j^2", color=THEME.text)
        with Image.open(typeset.raster_image) as image:
            pixel_width, pixel_height = image.size
        assert pixel_width / pixel_height == pytest.approx(
            typeset.natural_width / typeset.natural_height, rel=0.05
        )

    def test_typesetting_again_reuses_the_cached_images(
        self, *, typesetter: FormulaTypesetter
    ):
        """
        A formula typeset before is read from the cache instead of compiled again.
        """
        first = typesetter.typeset(latex="x^2", color=THEME.accent)
        written = first.vector_image.stat().st_mtime_ns
        second = typesetter.typeset(latex="x^2", color=THEME.accent)
        assert second == first
        assert second.vector_image.stat().st_mtime_ns == written

    def test_invalid_latex_raises(self, *, typesetter: FormulaTypesetter):
        """
        LaTeX that does not compile raises instead of producing a broken image.
        """
        with pytest.raises(FormulaTypesettingFailure):
            typesetter.typeset(latex=r"\frac{", color=THEME.text)


# %% a formula as a frame


SMALL = Resolution(width=640, height=360)
"""
A frame small enough that a test draws it quickly.
"""


def inked_columns(frame: np.ndarray, *, page: Color) -> np.ndarray:
    """
    :return: The columns of *frame* holding a pixel other than the page's colour.
    """
    differs = np.any(frame != np.array(tuple(page.to_red_green_blue_bytes())), axis=2)
    return np.flatnonzero(differs.any(axis=0))


@needs_latex
class TestFormulaSlide:
    """
    A formula shown on its own on a video slide.
    """

    def slide(self, *, typesetter: FormulaTypesetter, size: int = 48) -> FormulaSlide:
        """
        :return: A slide of a short formula at *size*, on the small frame.
        """
        return FormulaSlide(
            latex=r"E = m c^2",
            size=size,
            theme=THEME,
            resolution=SMALL,
            typesetter=typesetter,
        )

    def test_it_is_drawn_on_the_themes_page_in_its_text_colour(
        self, *, typesetter: FormulaTypesetter
    ):
        """
        The frame is the theme's page, and the formula's darkest ink is its text colour.
        """
        frame = self.slide(typesetter=typesetter).frame_at(moment=timedelta())
        pixels = frame.pixels
        assert pixels.shape == (SMALL.height, SMALL.width, 3)
        assert tuple(pixels[0, 0]) == tuple(THEME.page.to_red_green_blue_bytes())
        assert tuple(THEME.text.to_red_green_blue_bytes()) in {
            tuple(pixel) for pixel in pixels.reshape(-1, 3)
        }

    def test_it_is_centred_across(self, *, typesetter: FormulaTypesetter):
        """
        The formula stands as far from the left edge as from the right.
        """
        frame = self.slide(typesetter=typesetter).frame_at(moment=timedelta())
        columns = inked_columns(frame.pixels, page=THEME.page)
        assert columns[0] == pytest.approx(SMALL.width - 1 - columns[-1], abs=2)

    def test_it_grows_with_its_size(self, *, typesetter: FormulaTypesetter):
        """
        Doubling the size doubles the width the formula takes.
        """
        widths = []
        for size in (24, 48):
            frame = self.slide(typesetter=typesetter, size=size).frame_at(
                moment=timedelta()
            )
            columns = inked_columns(frame.pixels, page=THEME.page)
            widths.append(columns[-1] - columns[0] + 1)
        assert widths[1] == pytest.approx(2 * widths[0], rel=0.05)

    def test_it_keeps_the_shape_of_its_picture(self, *, typesetter: FormulaTypesetter):
        """
        The formula keeps the aspect ratio of the PNG it is drawn from, which LaTeX's
        tools crop differently from its SVG.
        """
        slide = FormulaSlide(
            latex="x", size=200, theme=THEME, resolution=SMALL, typesetter=typesetter
        )
        pixels = slide.frame_at(moment=timedelta()).pixels
        page = np.array(tuple(THEME.page.to_red_green_blue_bytes()))
        rows = np.flatnonzero(np.any(pixels != page, axis=2).any(axis=1))
        columns = inked_columns(pixels, page=THEME.page)
        with Image.open(typesetter.typeset(latex="x", color=THEME.text).raster_image) as image:
            picture_ratio = image.width / image.height
        drawn_ratio = (columns[-1] - columns[0] + 1) / (rows[-1] - rows[0] + 1)
        assert drawn_ratio == pytest.approx(picture_ratio, rel=0.05)

    def test_a_formula_too_wide_for_the_frame_is_narrowed(
        self, *, typesetter: FormulaTypesetter
    ):
        """
        A formula wider than the frame is scaled down to fit inside its margins.
        """
        frame = self.slide(typesetter=typesetter, size=400).frame_at(moment=timedelta())
        columns = inked_columns(frame.pixels, page=THEME.page)
        assert columns[0] > 0
        assert columns[-1] < SMALL.width - 1
