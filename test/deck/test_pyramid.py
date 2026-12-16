"""
Tests for :mod:`krrollywood.deck.pyramid`: a pyramid drawn as a lecture deck, the same
parts in the same order as its video, with what is said as speaker notes.
"""

from __future__ import annotations

import runpy
from datetime import timedelta
from pathlib import Path

import pytest
from PIL import Image
from pptx import Presentation

from krrollywood.cache import SceneCache
from krrollywood.deck.deck import Deck
from krrollywood.deck.elements import Picture
from krrollywood.deck.pdf import PDFRenderer
from krrollywood.deck.power_point import PowerPointRenderer
from krrollywood.deck.pyramid import (
    PyramidDeckLook,
    PyramidExhibitSlide,
    PyramidPointSlide,
)
from krrollywood.deck.geometry import Size
from krrollywood.deck.slides import Person, TitleSlide
from krrollywood.deck.style import PredefinedDeckTheme
from krrollywood.frame import Resolution
from krrollywood.pyramid import (
    DeductiveGrouping,
    EvidencedIdea,
    InductiveGrouping,
    InductiveOrder,
    MintoPyramid,
    PyramidEvidence,
    PyramidExhibit,
    PyramidIntroduction,
    SummarisingIdea,
)
from krrollywood.pyramid_slides import PyramidSlideLook, PyramidSlideRow
from krrollywood.pyramid_storyboard import PyramidNarrative, PyramidWording
from krrollywood.slides import SingleFrameSlide

RESOLUTION = Resolution.standard()

RUN_TABLE = SingleFrameSlide(
    picture=RESOLUTION.blank(grey=40), held_for=timedelta(seconds=1)
)
"""
The exhibit the author made of the runs, standing in for a table of results.
"""


def small_pyramid() -> MintoPyramid:
    """
    :return: A pyramid two levels deep: a key line of reasons, one of them argued from
        two premises borne out by a stated fact and by an exhibit, the other needing no
        showing.
    """
    return MintoPyramid(
        introduction=PyramidIntroduction(
            situation="The robot pours drinks in simulation.",
            complication="The kitchen wants it to pour for guests.",
            question="Should it pour for guests?",
        ),
        governing_thought=SummarisingIdea(
            statement="Let it pour for guests.",
            support=InductiveGrouping(
                question="Why?",
                kind="reasons",
                order=InductiveOrder.DEGREE,
                ideas=(
                    SummarisingIdea(
                        statement="It pours without spilling.",
                        support=DeductiveGrouping(
                            question="How do we know?",
                            ideas=(
                                EvidencedIdea(
                                    statement="It poured twelve times.",
                                    evidence=(
                                        PyramidEvidence(
                                            fact="Twelve pours were run.",
                                            source="run 7",
                                        ),
                                    ),
                                ),
                                EvidencedIdea(
                                    statement="It spilled in none of them.",
                                    evidence=(
                                        PyramidExhibit(
                                            fact="Every pour stayed in the cup.",
                                            exhibit=RUN_TABLE,
                                            source="Table 2",
                                        ),
                                    ),
                                ),
                            ),
                        ),
                    ),
                    EvidencedIdea(statement="Guests wait no longer than for a person."),
                ),
            ),
        ),
    )


@pytest.fixture
def look(tmp_path: Path) -> PyramidDeckLook:
    """
    The deck look, keeping the pictures of exhibits in a fresh directory.
    """
    return PyramidDeckLook(exhibits=SceneCache(name="exhibits", root=tmp_path))


@pytest.fixture
def deck(look: PyramidDeckLook) -> Deck:
    """
    The small pyramid as a deck.
    """
    return look.deck(pyramid=small_pyramid(), title="Pouring", author="test")


# %% the same parts as the video


def test_the_deck_has_a_slide_for_every_scene_of_the_video_saying_its_lines(
    deck: Deck,
) -> None:
    """
    Slide by slide, the speaker notes are the lines said over the video's scene in
    that place, one paragraph per line.
    """
    scenes = PyramidNarrative(pyramid=small_pyramid(), look=PyramidSlideLook()).scenes()

    assert [slide.speaker_notes() for slide in deck.slides] == [
        "\n\n".join(line.written for line in scene.lines) for scene in scenes
    ]


def test_each_slide_is_titled_with_the_question_its_point_answers(
    deck: Deck,
) -> None:
    """
    A grouping is titled with its question; the introduction, evidence and the recap
    with the wording's labels.
    """
    assert [slide.title for slide in deck.slides] == [
        "Introduction",
        "Why?",
        "How do we know?",
        "Evidence",
        "Evidence",
        "Evidence",
        "In short",
    ]


def test_the_footer_names_the_introduction_the_answer_and_the_recap(
    deck: Deck,
) -> None:
    """
    The deck has three sections, and every slide but the first and last belongs to the
    answer.
    """
    assert deck.sections == ["Introduction", "Answer", "In short"]
    assert [slide.section for slide in deck.slides] == [
        "Introduction",
        *["Answer"] * 5,
        "In short",
    ]


# %% the slides


def test_a_grouping_slide_shows_its_point_over_labelled_ideas(deck: Deck) -> None:
    """
    The key line's ideas are numbered; a deduction's conclusion is labelled as one.
    """
    key_line, deduction = deck.slides[1], deck.slides[2]

    assert isinstance(key_line, PyramidPointSlide)
    assert key_line.point == "Let it pour for guests."
    assert [(row.label, row.text) for row in key_line.rows] == [
        ("1", "It pours without spilling."),
        ("2", "Guests wait no longer than for a person."),
    ]
    assert [row.label for row in deduction.rows] == ["1", "So"]


def test_the_introduction_and_facts_are_labelled_in_the_looks_wording(
    tmp_path: Path,
) -> None:
    """
    The introduction's rows and a fact without the point are labelled with the
    wording given, and a stated fact with its source.
    """
    look = PyramidDeckLook(
        wording=PyramidWording(
            situation="Lage",
            complication="Komplikation",
            question="Frage",
            introduction="Einleitung",
        ),
        exhibits=SceneCache(name="exhibits", root=tmp_path),
    )
    slides = look.deck(pyramid=small_pyramid(), title="t", author="a").slides

    assert slides[0].title == "Einleitung"
    assert slides[0].point is None
    assert [row.label for row in slides[0].rows] == ["Lage", "Komplikation", "Frage"]
    assert [(row.label, row.text) for row in slides[3].rows] == [
        ("run 7", "Twelve pours were run.")
    ]


def test_an_exhibit_is_shown_as_a_picture_of_its_video(
    deck: Deck, look: PyramidDeckLook
) -> None:
    """
    The exhibit's slide states its fact over a picture of the exhibit, kept in the
    look's cache, and names its source.
    """
    slide = deck.slides[5]

    assert isinstance(slide, PyramidExhibitSlide)
    assert (slide.fact, slide.source) == ("Every pour stayed in the cup.", "Table 2")
    assert slide.picture.parent == look.exhibits.directory
    with Image.open(slide.picture) as picture:
        assert picture.size == (RESOLUTION.width, RESOLUTION.height)
        assert max(picture.convert("L").getextrema()) == 40


def test_an_exhibits_picture_fits_the_slide_at_its_own_shape(deck: Deck) -> None:
    """
    The picture is drawn at the exhibit's aspect ratio, within the page and below the
    fact.
    """
    slide = deck.slides[5]
    (picture,) = [
        element
        for element in slide.content(page_size=deck.page_size, theme=deck.theme)
        if isinstance(element, Picture)
    ]
    size = picture.displayed_size()

    assert size.width / size.height == pytest.approx(
        RESOLUTION.width / RESOLUTION.height
    )
    assert picture.position.y >= slide.text_area.top + slide.fact_height
    assert picture.position.x + size.width <= deck.page_size.width
    assert picture.position.y + size.height <= slide.text_area.bottom


def test_slides_given_before_the_pyramid_open_the_deck(look: PyramidDeckLook) -> None:
    """
    A title slide given to the deck comes first, before the introduction.
    """
    title_slide = TitleSlide(
        course="Course",
        title="Pouring",
        people=[Person(name="Someone")],
        place="Bremen",
        date="today",
    )
    deck = look.deck(
        pyramid=small_pyramid(), title="Pouring", author="test", opening=[title_slide]
    )

    assert deck.slides[0] is title_slide
    assert deck.slides[1].title == "Introduction"


# %% rendering


def test_the_deck_renders_to_power_point_with_its_speaker_notes(
    deck: Deck, tmp_path: Path
) -> None:
    """
    Every slide is written, with the lines said over it in its notes.
    """
    path = tmp_path / "pyramid.pptx"
    PowerPointRenderer(deck=deck, path=path).render()
    slides = Presentation(path).slides

    assert len(slides) == len(deck.slides)
    assert [slide.notes_slide.notes_text_frame.text for slide in slides] == [
        slide.speaker_notes() for slide in deck.slides
    ]


def test_the_deck_renders_to_pdf(deck: Deck, tmp_path: Path) -> None:
    """
    The PDF is written with a page per slide.
    """
    renderer = PDFRenderer(deck=deck, path=tmp_path / "pyramid.pdf")
    renderer.render()

    assert renderer.path.is_file()
    assert renderer.canvas.getPageNumber() - 1 == len(deck.slides)


# %% the example deck of the skill

EXAMPLE = (
    Path(__file__).resolve().parents[2]
    / "claude-plugin"
    / "skills"
    / "pyramid-video"
    / "example_deck.py"
)


@pytest.fixture(scope="module")
def example() -> dict:
    """
    The example deck's file, run under another name than ``__main__``.
    """
    return runpy.run_path(str(EXAMPLE), run_name="example")


def test_the_example_builds_a_deck_without_writing_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Run under another name than ``__main__``, the file builds its pyramid and leaves
    the deck unwritten.
    """
    written: list[Path] = []
    monkeypatch.setattr(
        PowerPointRenderer, "render", lambda self: written.append(self.path)
    )
    monkeypatch.setattr(PDFRenderer, "render", lambda self: written.append(self.path))
    example = runpy.run_path(str(EXAMPLE), run_name="example")

    assert isinstance(example["pyramid"](), MintoPyramid)
    assert written == []


def test_the_example_deck_opens_with_a_title_and_tells_its_pyramid(
    example: dict,
) -> None:
    """
    A title slide, then a slide per part of the pyramid, each with what is said over
    it in its notes.
    """
    made: Deck = example["deck"]()
    told = PyramidNarrative(
        pyramid=example["pyramid"](), look=PyramidSlideLook()
    ).scenes()

    assert isinstance(made.slides[0], TitleSlide)
    assert len(made.slides) == 1 + len(told)
    assert all(slide.speaker_notes() for slide in made.slides[1:])


def test_the_example_deck_renders_to_power_point_and_pdf(
    example: dict, tmp_path: Path
) -> None:
    """
    The example deck is written to both formats, a slide or page per slide.
    """
    made: Deck = example["deck"]()
    PowerPointRenderer(deck=made, path=tmp_path / "example.pptx").render()
    renderer = PDFRenderer(deck=made, path=tmp_path / "example.pdf")
    renderer.render()

    assert len(Presentation(tmp_path / "example.pptx").slides) == len(made.slides)
    assert renderer.canvas.getPageNumber() - 1 == len(made.slides)


# %% a crowded slide


def crowded_slide() -> PyramidPointSlide:
    """
    :return: A two-line point over five ideas of two lines each, too tall for the
        slide at the letters' own sizes.
    """
    idea = (
        "An idea long enough that it breaks over two lines of the slide, since it "
        "goes on and on about what it means for the audience and the author."
    )
    return PyramidPointSlide(
        point="A point long enough that it breaks over two lines of the slide, since "
        "it says a great deal about everything under it at once.",
        rows=tuple(PyramidSlideRow(label=str(n), text=idea) for n in range(1, 6)),
    )


def test_a_crowded_slide_sets_its_letters_smaller_to_stay_in_its_area() -> None:
    """
    Five long ideas under a long point would run into the footer; the slide sets them
    smaller, so they fit the area above it.
    """
    slide = crowded_slide()
    theme = PredefinedDeckTheme.UNI_BREMEN
    scale = slide.scale(theme=theme)

    assert slide.height(scale=1.0, theme=theme) > slide.text_area.height
    assert scale < 1.0
    assert slide.height(scale=scale, theme=theme) <= slide.text_area.height
    (frame,) = slide.content(page_size=Size(width=13.333, height=7.5), theme=theme)
    assert frame.font_size == pytest.approx(slide.font_size * scale)


def test_a_slide_that_fits_keeps_its_letters_at_their_own_sizes(deck: Deck) -> None:
    """
    The small pyramid's slides all fit at the letters' own sizes.
    """
    assert all(
        slide.scale(theme=deck.theme) == 1.0
        for slide in deck.slides
        if isinstance(slide, PyramidPointSlide)
    )
