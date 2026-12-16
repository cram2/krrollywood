"""
Tests of the themes a deck draws in, and the colours of the elements an author makes.
"""

from __future__ import annotations

from dataclasses import fields, replace
from operator import attrgetter
from pathlib import Path

import pytest
from krrood_image.color import Color
from pptx import Presentation
from reportlab.lib.fonts import tt2ps

from krrollywood.deck.deck import Deck
from krrollywood.deck.elements import Paragraph
from krrollywood.deck.pdf import PDFRenderer
from krrollywood.deck.power_point import PowerPointRenderer
from krrollywood.deck.slides import BulletSlide
from krrollywood.deck.style import DeckTheme, PredefinedDeckTheme
from krrollywood.lettering import PredefinedTypeface
from krrollywood.theme import PredefinedVideoTheme, Theme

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
        ("band", "ABDBF4"),
        ("faded_accent", "B4C6D6"),
        ("divider_heading", "44546A"),
        ("todo", "C2410C"),
        ("diagram_line", "555555"),
        ("diagram_label", "444444"),
    ],
)
def test_the_uni_bremen_deck_theme_keeps_the_deck_colours(
    attribute: str, hexadecimal: str
):
    """
    Each colour of the Uni Bremen deck theme is the one the deck drew that part in
    before decks took a theme, so no deck changes.
    """
    color = attrgetter(attribute)(PredefinedDeckTheme.UNI_BREMEN)
    assert color.to_hexadecimal(prefix="") == hexadecimal


@pytest.mark.parametrize("name", ["NEUTRAL", "DARK", "UNI_BREMEN"])
def test_a_video_matches_the_deck_of_its_theme(name: str):
    """
    Each predefined deck theme agrees with the video theme of its name on every colour
    a theme has.
    """
    deck, video = PredefinedDeckTheme[name], PredefinedVideoTheme[name]
    for color in fields(Theme):
        assert getattr(deck, color.name) == getattr(video, color.name)


def test_every_deck_theme_names_fonts_power_point_has():
    """
    Decks are set in Liberation whatever their colours, so their PowerPoint files name
    Arial and Courier New; a Uni Bremen video is set in the same fonts as its deck.
    """
    for theme in PredefinedDeckTheme:
        assert theme.typeface is PredefinedTypeface.LIBERATION
    assert PredefinedVideoTheme.UNI_BREMEN.typeface is PredefinedTypeface.LIBERATION


def test_an_element_an_author_makes_is_drawn_in_the_uni_bremen_colours():
    """
    An element knows no deck when it is made, so it takes the Uni Bremen colours unless
    given others.
    """
    assert Paragraph(text="x").color == PredefinedDeckTheme.UNI_BREMEN.text


# %% other themes


@pytest.fixture
def dark_theme() -> DeckTheme:
    """
    A deck theme in the colours of the dark video theme.
    """
    dark = PredefinedVideoTheme.DARK
    grey = Color.from_hexadecimal(hexadecimal_color="#8B949E")
    return DeckTheme(
        **{color.name: getattr(dark, color.name) for color in fields(Theme)},
        band=grey,
        faded_accent=grey,
        divider_heading=grey,
        todo=grey,
        diagram_line=grey,
        diagram_label=grey,
    )


@pytest.fixture
def dark_power_point(dark_theme: DeckTheme, tmp_path: Path) -> Presentation:
    """
    A deck in the dark theme with one bullet slide and its take-away, as PowerPoint.
    """
    slide = BulletSlide(
        title="Title",
        paragraphs=Paragraph.bullet_points(
            texts=[Paragraph(text="body", color=dark_theme.text)]
        ),
        take_away="away",
    )
    deck = Deck(title="", author="", slides=[slide], theme=dark_theme)
    path = tmp_path / "deck.pptx"
    PowerPointRenderer(deck=deck, path=path).render()
    return Presentation(path)


def test_what_the_deck_draws_itself_follows_its_theme(
    dark_theme: DeckTheme, dark_power_point: Presentation
):
    """
    The title and the take-away, which the deck lays out itself, are written in the
    dark theme's accent and text colours, like a paragraph made in that theme's text
    colour.
    """
    colours = {
        run.text: str(run.font.color.rgb)
        for shape in dark_power_point.slides[0].shapes
        if shape.has_text_frame
        for paragraph in shape.text_frame.paragraphs
        for run in paragraph.runs
    }
    assert colours["Title"] == dark_theme.accent.to_hexadecimal(prefix="")
    assert colours["body"] == dark_theme.text.to_hexadecimal(prefix="")
    assert colours[" away"] == dark_theme.text.to_hexadecimal(prefix="")


def test_power_point_paints_each_slide_in_the_page_colour(
    dark_theme: DeckTheme, dark_power_point: Presentation
):
    """
    A deck in the dark theme writes its slides on that theme's page colour, not on the
    template's white, so its light text can be read.
    """
    background = dark_power_point.slides[0].background.fill
    page = dark_theme.page.to_hexadecimal(prefix="")
    assert str(background.fore_color.rgb) == page


# %% fonts


def power_point_fonts(*, deck: Deck, path: Path) -> dict[str, str]:
    """
    :param deck: A deck.
    :param path: Where its PowerPoint file is written.
    :return: The font each run of its first slide names, by the run's text.
    """
    PowerPointRenderer(deck=deck, path=path).render()
    return {
        run.text: run.font.name
        for shape in Presentation(path).slides[0].shapes
        if shape.has_text_frame
        for paragraph in shape.text_frame.paragraphs
        for run in paragraph.runs
    }


@pytest.fixture
def font_slide() -> BulletSlide:
    """
    A slide with running text, code and a symbol.
    """
    return BulletSlide(
        title="Title",
        paragraphs=[Paragraph(text="text {m:code} {y:→}")],
    )


def test_a_uni_bremen_deck_names_the_fonts_its_files_stand_in_for(
    font_slide: BulletSlide, tmp_path: Path
):
    """
    The PowerPoint file names Arial, Courier New and Cambria Math, which the PDF's
    Liberation and DejaVu files stand in for.
    """
    deck = Deck(title="", author="", slides=[font_slide])
    fonts = power_point_fonts(deck=deck, path=tmp_path / "deck.pptx")
    assert fonts["text "] == "Arial"
    assert fonts["code"] == "Courier New"
    assert fonts["→"] == "Cambria Math"


def test_a_deck_is_set_in_the_typeface_of_its_theme(
    dark_theme: DeckTheme, font_slide: BulletSlide, tmp_path: Path
):
    """
    A deck whose theme takes the DejaVu typeface names DejaVu in its PowerPoint file
    and embeds DejaVu, and no Liberation, in its PDF.
    """
    theme = replace(dark_theme, typeface=PredefinedTypeface.DEJAVU)
    deck = Deck(title="", author="", slides=[font_slide], theme=theme)
    fonts = power_point_fonts(deck=deck, path=tmp_path / "deck.pptx")
    assert fonts["text "] == "DejaVu Sans"
    assert fonts["code"] == "DejaVu Sans Mono"
    renderer = PDFRenderer(deck=deck, path=tmp_path / "deck.pdf")
    renderer.render()
    embedded = renderer.path.read_bytes()
    assert b"DejaVuSansMono" in embedded
    assert b"Liberation" not in embedded


def test_bold_and_italic_text_of_a_dejavu_deck_take_their_own_files(
    dark_theme: DeckTheme, tmp_path: Path
):
    """
    In the DejaVu typeface the symbol font is the sans-serif family's regular file;
    registering it must not send bold and italic running text to that file too.
    """
    theme = replace(dark_theme, typeface=PredefinedTypeface.DEJAVU)
    deck = Deck(title="", author="", slides=[], theme=theme)
    PDFRenderer(deck=deck, path=tmp_path / "deck.pdf")
    assert tt2ps("DejaVuSans", 1, 0) == "DejaVuSans-Bold"
    assert tt2ps("DejaVuSans", 0, 1) == "DejaVuSans-Oblique"


@pytest.mark.parametrize("theme", list(PredefinedDeckTheme))
def test_every_predefined_theme_renders_a_deck(
    theme: PredefinedDeckTheme, font_slide: BulletSlide, tmp_path: Path
):
    """
    A deck renders to PowerPoint and PDF in each predefined theme, its title in the
    theme's accent.
    """
    deck = Deck(title="", author="", slides=[font_slide], theme=theme)
    fonts = power_point_fonts(deck=deck, path=tmp_path / "deck.pptx")
    assert fonts["text "] == "Arial"
    colours = {
        run.text: str(run.font.color.rgb)
        for shape in Presentation(tmp_path / "deck.pptx").slides[0].shapes
        if shape.has_text_frame
        for paragraph in shape.text_frame.paragraphs
        for run in paragraph.runs
    }
    assert colours["Title"] == theme.accent.to_hexadecimal(prefix="")
    renderer = PDFRenderer(deck=deck, path=tmp_path / "deck.pdf")
    renderer.render()
    assert renderer.path.stat().st_size > 0
