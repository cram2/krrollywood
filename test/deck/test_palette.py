"""
Tests of the colours a deck draws in: its theme and palette, and the colours of the
elements an author makes.
"""

from __future__ import annotations

from operator import attrgetter
from pathlib import Path

import pytest
from pptx import Presentation

from krrollywood.deck.deck import Deck
from krrollywood.deck.elements import Paragraph
from krrollywood.deck.power_point import PowerPointRenderer
from krrollywood.deck.slides import BulletSlide
from krrollywood.deck.style import DeckPalette
from krrollywood.theme import VideoTheme

# %% the Uni Bremen look


@pytest.mark.parametrize(
    ("attribute", "hexadecimal"),
    [
        ("text", "000000"),
        ("page", "FFFFFF"),
        ("accent", "144F78"),
        ("alert", "8C021F"),
        ("marker", "FFF1B8"),
        ("muted", "6B6B6B"),
        ("panel", "F3F3F3"),
        ("hairline", "C8C8C8"),
        ("syntax.keyword", "0033B3"),
        ("syntax.string", "067D17"),
        ("syntax.comment", "8C8C8C"),
        ("syntax.number", "1750EB"),
        ("syntax.call", "00627A"),
    ],
)
def test_the_uni_bremen_theme_keeps_the_deck_colours(attribute: str, hexadecimal: str):
    """
    Each colour of the Uni Bremen theme is the one the deck drew that part in before
    decks took a theme, so no deck changes.
    """
    color = attrgetter(attribute)(VideoTheme.uni_bremen())
    assert color.to_hexadecimal(prefix="") == hexadecimal


@pytest.mark.parametrize(
    ("attribute", "hexadecimal"),
    [
        ("band", "ABDBF4"),
        ("faded_accent", "B4C6D6"),
        ("divider_heading", "44546A"),
        ("todo", "C2410C"),
        ("diagram_line", "555555"),
        ("diagram_label", "444444"),
    ],
)
def test_the_uni_bremen_palette_keeps_the_deck_colours(
    attribute: str, hexadecimal: str
):
    """
    Each colour of the Uni Bremen palette is the one the deck drew that part in before.
    """
    color = getattr(DeckPalette.uni_bremen(), attribute)
    assert color.to_hexadecimal(prefix="") == hexadecimal


def test_an_element_an_author_makes_is_drawn_in_the_uni_bremen_colours():
    """
    An element knows no deck when it is made, so it takes the Uni Bremen colours unless
    given others.
    """
    assert Paragraph(text="x").color == VideoTheme.uni_bremen().text


# %% other themes


@pytest.fixture
def dark_power_point(tmp_path: Path) -> Presentation:
    """
    A deck in the dark theme with one bullet slide and its take-away, as PowerPoint.
    """
    theme = VideoTheme.dark()
    slide = BulletSlide(
        title="Title",
        paragraphs=Paragraph.bullet_points(
            texts=[Paragraph(text="body", color=theme.text)]
        ),
        take_away="away",
    )
    deck = Deck(title="", author="", slides=[slide], theme=theme)
    path = tmp_path / "deck.pptx"
    PowerPointRenderer(deck=deck, path=path).render()
    return Presentation(path)


def test_what_the_deck_draws_itself_follows_its_theme(dark_power_point: Presentation):
    """
    The title and the take-away, which the deck lays out itself, are written in the
    dark theme's accent and text colours, like a paragraph made in that theme's text
    colour.
    """
    theme = VideoTheme.dark()
    colours = {
        run.text: str(run.font.color.rgb)
        for shape in dark_power_point.slides[0].shapes
        if shape.has_text_frame
        for paragraph in shape.text_frame.paragraphs
        for run in paragraph.runs
    }
    assert colours["Title"] == theme.accent.to_hexadecimal(prefix="")
    assert colours["body"] == theme.text.to_hexadecimal(prefix="")
    assert colours[" away"] == theme.text.to_hexadecimal(prefix="")


def test_power_point_paints_each_slide_in_the_page_colour(
    dark_power_point: Presentation,
):
    """
    A deck in the dark theme writes its slides on that theme's page colour, not on the
    template's white, so its light text can be read.
    """
    background = dark_power_point.slides[0].background.fill
    page = VideoTheme.dark().page.to_hexadecimal(prefix="")
    assert str(background.fore_color.rgb) == page
