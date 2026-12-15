"""
Tests for :mod:`krrollywood.pyramid_storyboard` and :mod:`krrollywood.pyramid_slides`: a
pyramid told top-down as narrated scenes, drawn as still slides, and made into a video.
"""

from __future__ import annotations

from datetime import timedelta

import numpy as np
import pytest

from krrood_image.image import ColorImage
from krrollywood.encoding import EncoderPreset, H264Encoder, VideoFile
from krrollywood.frame import Resolution
from krrollywood.narration import NarratedScene
from krrollywood.production import VideoProduction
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
from krrollywood.pyramid_slides import (
    PyramidPointSlide,
    PyramidSlideLook,
    PyramidSlideRow,
)
from krrollywood.pyramid_storyboard import PyramidNarrative, PyramidWording
from krrollywood.slides import SingleFrameSlide
from krrollywood.speech import SoundLevel
from krrollywood.theme import VideoTheme
from krrollywood.timeline import TimelineStyle

from .voices import EvenlyPacedTextToSpeech

RESOLUTION = Resolution.standard()
FRAMES_PER_SECOND = 10
VOICE = EvenlyPacedTextToSpeech(
    time_per_word=timedelta(seconds=0.2),
    sample_rate=16_000,
    level=SoundLevel(decibels=-20.0),
)
"""
A voice at a rate an audio encoder takes, quiet enough not to clip.
"""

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


def said(scene: NarratedScene) -> list[str]:
    """
    :param scene: A narrated scene.
    :return: What is said over it, in order.
    """
    return [line.written for line in scene.lines]


@pytest.fixture
def scenes() -> list[NarratedScene]:
    """
    The small pyramid's scenes, drawn as slides.
    """
    return PyramidNarrative(pyramid=small_pyramid(), look=PyramidSlideLook()).scenes()


# %% what is said, scene by scene


def test_the_story_is_told_from_the_top_down(scenes: list[NarratedScene]) -> None:
    """
    The introduction, the answer with its key line, the grouping under it, the evidence
    of each idea that has some, and a recap, each saying its own lines.
    """
    assert [said(scene) for scene in scenes] == [
        [
            "The robot pours drinks in simulation.",
            "The kitchen wants it to pour for guests.",
            "Should it pour for guests?",
        ],
        [
            "Let it pour for guests.",
            "It pours without spilling.",
            "Guests wait no longer than for a person.",
        ],
        [
            "It pours without spilling.",
            "It poured twelve times.",
            "It spilled in none of them.",
        ],
        ["It poured twelve times.", "Twelve pours were run."],
        ["It spilled in none of them."],
        ["Every pour stayed in the cup."],
        [
            "It pours without spilling.",
            "Guests wait no longer than for a person.",
            "Let it pour for guests.",
        ],
    ]


def test_an_exhibit_is_shown_as_the_video_its_author_made(
    scenes: list[NarratedScene],
) -> None:
    """
    The exhibit plays as its own scene, its fact said over it; every other scene is
    drawn by the look.
    """
    assert scenes[5].role_taker is RUN_TABLE
    assert all(
        isinstance(scene.role_taker, PyramidPointSlide)
        for number, scene in enumerate(scenes)
        if number != 5
    )


def test_the_storyboard_pauses_between_lines_as_the_look_paces_them() -> None:
    """
    The look's pause is the storyboard's, so an animated scene's beats meet its lines.
    """
    look = PyramidSlideLook(pause=timedelta(seconds=0.3))
    storyboard = PyramidNarrative(pyramid=small_pyramid(), look=look).storyboard()

    assert storyboard.pause == look.pause
    assert len(storyboard.scenes) == 7


def test_an_exhibit_is_compared_by_its_fact_alone() -> None:
    """
    Two exhibits of one fact are one piece of evidence, whatever they show, so a pyramid
    holding pictures is compared without comparing them.
    """
    shown = PyramidExhibit(fact="Every pour stayed in the cup.", exhibit=RUN_TABLE)
    again = PyramidExhibit(
        fact="Every pour stayed in the cup.",
        exhibit=SingleFrameSlide(
            picture=RESOLUTION.blank(grey=200), held_for=timedelta(seconds=1)
        ),
    )

    assert shown == again
    assert small_pyramid() == small_pyramid()


# %% the slides


def test_the_introduction_is_labelled_in_the_looks_wording() -> None:
    """
    The situation, complication and question are labelled with the wording given.
    """
    look = PyramidSlideLook(
        wording=PyramidWording(
            situation="Lage", complication="Komplikation", question="Frage"
        )
    )
    slide = PyramidNarrative(pyramid=small_pyramid(), look=look).scenes()[0].role_taker

    assert [row.label for row in slide.rows] == ["Lage", "Komplikation", "Frage"]
    assert slide.point is None


def test_a_grouping_slide_shows_its_question_point_and_ideas(
    scenes: list[NarratedScene],
) -> None:
    """
    An inductive grouping's ideas are numbered; a deduction's conclusion is labelled as
    one.
    """
    key_line = scenes[1].role_taker
    deduction = scenes[2].role_taker

    assert (key_line.label, key_line.point) == ("Why?", "Let it pour for guests.")
    assert [row.label for row in key_line.rows] == ["1", "2"]
    assert [row.label for row in deduction.rows] == ["1", "So"]


def test_a_stated_fact_is_labelled_with_its_source(
    scenes: list[NarratedScene],
) -> None:
    """
    A fact is labelled with its source, and the idea with only an exhibit shows no
    rows.
    """
    assert [(row.label, row.text) for row in scenes[3].role_taker.rows] == [
        ("run 7", "Twelve pours were run.")
    ]
    assert scenes[4].role_taker.rows == ()


def test_a_slide_writes_above_the_subtitles_and_leaves_their_band_clear() -> None:
    """
    A slide with a point long enough to break writes on the stage, and nothing in the
    band the subtitles are drawn in.
    """
    theme = VideoTheme.neutral()
    slide = PyramidPointSlide(
        label="Why?",
        point="A point long enough that it has to break over more than one line of the "
        "slide to fit.",
        rows=(),
        theme=theme,
    )
    frame = slide.frame_at(moment=timedelta(0))
    page = tuple(theme.page.to_red_green_blue_bytes())
    band = slice(int(RESOLUTION.stage_height), RESOLUTION.height)

    assert (frame.pixels[band] == page).all()
    assert not (frame.pixels[: int(RESOLUTION.stage_height)] == page).all()


def test_a_slide_of_many_long_rows_makes_its_letters_smaller_to_stay_clear() -> None:
    """
    Rows too many and too long for the room above the subtitles are set smaller, so
    the band stays clear.
    """
    theme = VideoTheme.neutral()
    row = PyramidSlideRow(
        label="A long source, Table 4 of the report on the kitchen trials",
        text="An idea long enough that it breaks over two lines of the slide, or "
        "maybe even three of them.",
    )
    slide = PyramidPointSlide(
        label="Why?", point="Let it pour for guests.", rows=(row,) * 6, theme=theme
    )
    frame = slide.frame_at(moment=timedelta(0))
    band = slice(int(RESOLUTION.stage_height), RESOLUTION.height)

    assert slide.layout(scale=1.0).height > RESOLUTION.stage_height
    assert (frame.pixels[band] == tuple(theme.page.to_red_green_blue_bytes())).all()


# %% the video


@pytest.fixture(scope="module")
def made(tmp_path_factory: pytest.TempPathFactory) -> tuple[VideoFile, VideoProduction]:
    """
    The small pyramid made into a video in slides, said by the test voice, once.
    """
    production = VideoProduction(
        storyboard=PyramidNarrative(
            pyramid=small_pyramid(), look=PyramidSlideLook()
        ).storyboard(),
        voice=VOICE,
        timeline_style=TimelineStyle(frames_per_second=FRAMES_PER_SECOND),
        encoder=H264Encoder(preset=EncoderPreset.FAST),
    )
    video = production.written_to(
        path=tmp_path_factory.mktemp("pyramid") / "pyramid.mp4"
    )
    return video, production


def test_a_pyramid_is_made_into_a_video_as_long_as_its_narration(
    made: tuple[VideoFile, VideoProduction],
) -> None:
    """
    The video plays every scene, at the size and rate asked for, as long as its
    narrated timeline within a frame and a half.
    """
    video, production = made
    narrated = production.narrated_timeline()

    assert video.resolution == RESOLUTION
    assert len(narrated.scenes) == 7
    assert video.duration.total_seconds() == pytest.approx(
        narrated.duration.total_seconds(), abs=1.5 / FRAMES_PER_SECOND
    )


def test_the_exhibit_plays_in_the_video(
    made: tuple[VideoFile, VideoProduction],
) -> None:
    """
    Midway through the exhibit's scene, the video shows the exhibit's dark picture.
    """
    video, production = made
    narrated = production.narrated_timeline()
    start = narrated.starts()[5]
    shown: ColorImage = video.frame_at(moment=start + narrated.scenes[5].duration / 2)

    assert shown.pixels[: int(RESOLUTION.stage_height)].mean() < 60
