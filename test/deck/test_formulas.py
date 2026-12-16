"""
Tests of formulas on a deck's slides: their size and how each format draws them.
"""

from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

import pytest
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from krrollywood.deck.deck import Deck
from krrollywood.deck.elements import Formula
from krrollywood.deck.geometry import Rectangle
from krrollywood.deck.pdf import PDFRenderer
from krrollywood.deck.power_point import PowerPointRenderer

# %% sizing


@pytest.mark.skipif(shutil.which("latex") is None, reason="needs a TeX installation")
class TestFormulaOnASlide:
    """
    A formula sized on a slide and drawn by each renderer.
    """

    def test_formula_grows_with_its_font_size(self, *, formula_deck: Deck):
        """
        Doubling the font size doubles the size of the formula.
        """
        (formula,) = formula_deck.slides[0].items
        larger = replace(formula, font_size=2 * formula.font_size)
        assert larger.displayed_area().width == pytest.approx(
            2 * formula.displayed_area().width
        )

    def test_formula_too_wide_for_its_area_is_scaled_down(self, *, formula_deck: Deck):
        """
        A formula wider than its area is shrunk to the area's width.
        """
        (formula,) = formula_deck.slides[0].items
        narrow = replace(formula, area=Rectangle(left=1, top=1, width=0.5, height=2))
        assert narrow.displayed_area().width == pytest.approx(narrow.area.width)

    # %% rendering

    def test_pdf_draws_formulas_as_vectors(self, *, formula_deck: Deck, tmp_path: Path):
        """
        The PDF draws the formula's outlines instead of embedding an image.
        """
        renderer = PDFRenderer(deck=formula_deck, path=tmp_path / "deck.pdf")
        renderer.render()
        assert renderer.path.read_bytes().count(b"/Subtype /Image") == 0

    def test_power_point_shows_formulas_as_pictures(
        self, *, formula_deck: Deck, tmp_path: Path
    ):
        """
        PowerPoint cannot take SVG, so the slide shows the formula's PNG.
        """
        path = tmp_path / "deck.pptx"
        PowerPointRenderer(deck=formula_deck, path=path).render()
        (shape,) = Presentation(path).slides[0].shapes
        (formula,) = formula_deck.slides[0].items
        assert shape.shape_type == MSO_SHAPE_TYPE.PICTURE
        assert shape.image.blob == formula.typeset_formula.raster_image.read_bytes()
