"""
Tests of the colours a deck draws in: the roles of its theme and palette, and colours an
author picks.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from krrood_image.color import Color
from pptx import Presentation

from krrollywood.deck.deck import Deck
from krrollywood.deck.elements import Paragraph
from krrollywood.deck.power_point import PowerPointRenderer
from krrollywood.deck.slides import BulletSlide
from krrollywood.deck.style import DeckColor
from krrollywood.theme import VideoTheme

# %% roles


@pytest.mark.parametrize(
    ("role", "hexadecimal"),
    [
        (DeckColor.TEXT, "000000"),
        (DeckColor.PAGE, "FFFFFF"),
        (DeckColor.ACCENT, "144F78"),
        (DeckColor.BAND, "ABDBF4"),
        (DeckColor.FADED_ACCENT, "B4C6D6"),
        (DeckColor.ALERT, "8C021F"),
        (DeckColor.TODO, "C2410C"),
        (DeckColor.MARKER, "FFF1B8"),
        (DeckColor.MUTED, "6B6B6B"),
        (DeckColor.DIAGRAM_LINE, "555555"),
        (DeckColor.DIAGRAM_LABEL, "444444"),
        (DeckColor.DIVIDER_HEADING, "44546A"),
        (DeckColor.PANEL, "F3F3F3"),
        (DeckColor.HAIRLINE, "C8C8C8"),
        (DeckColor.CODE_KEYWORD, "0033B3"),
        (DeckColor.CODE_STRING, "067D17"),
        (DeckColor.CODE_COMMENT, "8C8C8C"),
        (DeckColor.CODE_NUMBER, "1750EB"),
        (DeckColor.CODE_NAME, "00627A"),
    ],
)
def test_the_default_deck_keeps_the_uni_bremen_colours(
    role: DeckColor, hexadecimal: str
):
    """
    Each role of a deck in the default theme and palette is the colour the Uni Bremen
    look gave it before decks took a theme, so no deck changes.
    """
    deck = Deck(title="", author="", slides=[])
    assert deck.resolved_color(color=role).to_hexadecimal(prefix="") == hexadecimal


def test_a_colour_the_author_picks_is_drawn_as_it_is():
    """
    A colour that is no role stays itself, whatever the theme.
    """
    picked = Color.from_hexadecimal(hexadecimal_color="#DDF0D8")
    deck = Deck(title="", author="", slides=[], theme=VideoTheme.dark())
    assert deck.resolved_color(color=picked) == picked


# %% themes


def test_a_deck_in_another_theme_writes_in_its_colours(tmp_path: Path):
    """
    A deck in the dark theme writes its text and its title in that theme's text and
    accent colours.
    """
    theme = VideoTheme.dark()
    slide = BulletSlide(
        title="Title", paragraphs=Paragraph.bullet_points(texts=["body"])
    )
    deck = Deck(title="", author="", slides=[slide], theme=theme)
    path = tmp_path / "deck.pptx"
    PowerPointRenderer(deck=deck, path=path).render()
    colours = {
        run.text: str(run.font.color.rgb)
        for shape in Presentation(path).slides[0].shapes
        if shape.has_text_frame
        for paragraph in shape.text_frame.paragraphs
        for run in paragraph.runs
    }
    assert colours["Title"] == theme.accent.to_hexadecimal(prefix="")
    assert colours["body"] == theme.text.to_hexadecimal(prefix="")


def test_power_point_paints_each_slide_in_the_page_colour(tmp_path: Path):
    """
    A deck in the dark theme writes its slides on that theme's page colour, not on the
    template's white, so its light text can be read.
    """
    theme = VideoTheme.dark()
    slide = BulletSlide(
        title="Title", paragraphs=Paragraph.bullet_points(texts=["body"])
    )
    deck = Deck(title="", author="", slides=[slide], theme=theme)
    path = tmp_path / "deck.pptx"
    PowerPointRenderer(deck=deck, path=path).render()
    background = Presentation(path).slides[0].background.fill
    assert str(background.fore_color.rgb) == theme.page.to_hexadecimal(prefix="")
