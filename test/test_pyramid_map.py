"""
Tests for :mod:`krrollywood.pyramid_map`: the map of a pyramid in a corner of every
scene, lit by where the scene stands in the argument.
"""

from __future__ import annotations

from datetime import timedelta

import numpy as np
import pytest

from krrood_image.color import Color
from krrollywood.frame import Resolution
from krrollywood.narration import NarratedScene
from krrollywood.pyramid import EvidencedIdea, PyramidExhibit, SummarisingIdea
from krrollywood.pyramid_map import (
    PyramidMap,
    PyramidMapLayout,
    PyramidMappedSlide,
    PyramidMappedVideo,
)
from krrollywood.pyramid_slides import PyramidPointSlide, PyramidSlideLook
from krrollywood.pyramid_storyboard import PyramidFocus, PyramidNarrative
from krrollywood.theme import PredefinedVideoTheme
from krrollywood.video import Video

from .test_pyramid_storyboard import RUN_TABLE, VOICE, small_pyramid

THEME = PredefinedVideoTheme.DARK
RESOLUTION = Resolution.standard()


def mapped_look() -> PyramidSlideLook:
    """
    :return: The still look in the dark theme, with a map.
    """
    return PyramidSlideLook(theme=THEME, pyramid_map=PyramidMap(theme=THEME))


def pixel_at(*, frame: np.ndarray, x: float, y: float) -> tuple[int, ...]:
    """
    :param frame: The pixels of a picture.
    :param x: Pixels from its left edge.
    :param y: Pixels from its top edge.
    :return: The colour of the pixel there.
    """
    return tuple(int(channel) for channel in frame[round(y), round(x)])


def bytes_of(color: Color) -> tuple[int, ...]:
    """
    :param color: A colour of the theme.
    :return: Its red, green and blue bytes.
    """
    return tuple(int(channel) for channel in color.to_red_green_blue_bytes())


# %% where each part stands


def test_each_part_stands_where_it_says_in_the_pyramid() -> None:
    """
    The introduction stands before the pyramid; a grouping is about its point and says
    its ideas; an idea with stated facts says them; an exhibit is about itself; the
    recap says the governing thought and the key line.
    """
    pyramid = small_pyramid()
    parts = PyramidSlideLook().parts(pyramid=pyramid)
    reason = pyramid.key_line.ideas[0]
    assert isinstance(reason, SummarisingIdea)
    premise, observed = reason.support.ideas
    assert isinstance(premise, EvidencedIdea) and isinstance(observed, EvidencedIdea)
    exhibit = observed.evidence[0]
    assert isinstance(exhibit, PyramidExhibit)

    assert parts[0].focus == PyramidFocus()
    assert parts[1].focus.subject is pyramid.governing_thought
    assert parts[1].focus.said == (pyramid.governing_thought, *pyramid.key_line.ideas)
    assert parts[2].focus.subject is reason
    assert parts[3].focus.said == (premise, premise.evidence[0])
    assert parts[5].focus.subject is exhibit
    assert parts[-1].focus.said == (
        pyramid.governing_thought,
        *pyramid.key_line.ideas,
    )


def test_a_focus_says_only_the_very_stone_it_holds() -> None:
    """
    A focus holding one idea does not say another idea equal to it.
    """
    idea = EvidencedIdea(statement="It pours.")
    focus = PyramidFocus(subject=idea, said=(idea,))

    assert focus.says(stone=idea)
    assert not focus.says(stone=EvidencedIdea(statement="It pours."))


def test_every_stone_names_the_stones_right_under_it() -> None:
    """
    A point stands on its group's ideas, an idea at the bottom on its evidence, and
    evidence on nothing.
    """
    pyramid = small_pyramid()
    reason = pyramid.key_line.ideas[0]
    assert isinstance(reason, SummarisingIdea)
    premise = reason.support.ideas[0]
    assert isinstance(premise, EvidencedIdea)

    assert pyramid.governing_thought.supporting_stones == pyramid.key_line.ideas
    assert premise.supporting_stones == premise.evidence
    assert premise.evidence[0].supporting_stones == ()


# %% the layout


def test_the_layout_places_every_stone_under_the_one_it_supports() -> None:
    """
    The governing thought stands on top over the middle of the slots, and every
    stone is one level below the stone it stands under; evidence sits under its idea.
    """
    pyramid = small_pyramid()
    layout = PyramidMapLayout.laid_out(pyramid=pyramid)
    top = layout.stone_of(stone=pyramid.governing_thought)

    assert top.level == 0 and top.above is None
    assert layout.levels == 4
    assert layout.slots == 3
    assert top.across == pytest.approx(1.25)
    for stone in layout.stones:
        if stone.above is not None:
            assert stone.level == layout.stone_of(stone=stone.above).level + 1
    assert sum(stone.is_evidence for stone in layout.stones) == 2


# %% the picture


def test_the_map_lights_what_the_scene_says_over_what_was_told_and_what_is_ahead() -> (
    None
):
    """
    A stone the scene says is filled in the accent colour, one told before in the text
    colour, and one still ahead is left hollow.
    """
    pyramid = small_pyramid()
    layout = PyramidMapLayout.laid_out(pyramid=pyramid)
    pyramid_map = PyramidMap(theme=THEME)
    reason, waiting = pyramid.key_line.ideas
    assert isinstance(reason, SummarisingIdea)
    premise = reason.support.ideas[0]
    picture = pyramid_map.picture(
        layout=layout,
        focus=PyramidFocus(subject=reason, said=(reason, *reason.support.ideas)),
        told=(pyramid.governing_thought, waiting),
    ).pixels

    def centre_of(stone: object) -> tuple[int, ...]:
        """
        :param stone: A stone of the small pyramid.
        :return: The colour of the picture at its centre.
        """
        point = pyramid_map.centre(
            stone=layout.stone_of(stone=stone), layout=layout
        )
        return pixel_at(frame=picture, x=point.x, y=point.y)

    assert picture.shape[:2] == (pyramid_map.height, pyramid_map.width)
    assert centre_of(premise) == bytes_of(THEME.accent)
    assert centre_of(pyramid.governing_thought) == bytes_of(THEME.text)
    assert centre_of(premise.evidence[0]) == bytes_of(THEME.panel)


# %% the scenes


@pytest.fixture
def mapped_scenes() -> list[NarratedScene]:
    """
    The small pyramid's scenes, drawn as slides with the map.
    """
    return PyramidNarrative(pyramid=small_pyramid(), look=mapped_look()).scenes()


def test_a_look_with_a_map_draws_it_over_every_scene_exhibits_included(
    mapped_scenes: list[NarratedScene],
) -> None:
    """
    Every scene shows the map in its box, the author's exhibit too, which stays the
    slide its author made under it.
    """
    pyramid_map = mapped_look().pyramid_map
    box = pyramid_map.box
    exhibit = mapped_scenes[5].role_taker

    assert isinstance(exhibit, PyramidMappedSlide)
    assert exhibit.slide is RUN_TABLE
    for scene in mapped_scenes:
        frame = scene.role_taker.frame_at(moment=timedelta(0)).pixels
        corner = frame[
            round(box.top) : round(box.bottom), round(box.left) : round(box.right)
        ]
        assert (corner == scene.role_taker.picture.pixels).all()


def test_a_look_without_a_map_leaves_its_scenes_as_drawn() -> None:
    """
    Without a map, the exhibit is played as its author made it.
    """
    scenes = PyramidNarrative(
        pyramid=small_pyramid(), look=PyramidSlideLook()
    ).scenes()

    assert scenes[5].role_taker is RUN_TABLE


def test_a_mapped_slide_is_held_as_long_as_its_lines_need() -> None:
    """
    The storyboard holds a slide with the map longer, as it would the slide alone.
    """
    storyboard = PyramidNarrative(
        pyramid=small_pyramid(), look=mapped_look()
    ).storyboard()
    storyboard.fitted_to(voice=VOICE)

    for scene in storyboard.scenes:
        said = sum(
            (line.spoken_by(voice=VOICE).duration for line in scene.lines),
            timedelta(0),
        )
        assert scene.role_taker.duration >= said


def test_a_mapped_video_plays_as_long_as_its_scene() -> None:
    """
    A scene that is no slide keeps its own length under the map, and its frames.
    """

    class Grey(Video):
        """
        Three seconds of grey.
        """

        @property
        def duration(self) -> timedelta:
            return timedelta(seconds=3)

        def frame_at(self, *, moment: timedelta):
            return RESOLUTION.blank(grey=90)

    pyramid = small_pyramid()
    pyramid_map = PyramidMap(theme=THEME)
    mapped = pyramid_map.over(
        scene=Grey(),
        layout=PyramidMapLayout.laid_out(pyramid=pyramid),
        focus=PyramidFocus(),
        told=(),
    )
    frame = mapped.frame_at(moment=timedelta(seconds=1)).pixels

    assert isinstance(mapped, PyramidMappedVideo)
    assert mapped.duration == timedelta(seconds=3)
    assert pixel_at(frame=frame, x=10, y=10) == (90, 90, 90)
    assert pixel_at(
        frame=frame, x=pyramid_map.box.left + 1, y=pyramid_map.box.top + 1
    ) != (90, 90, 90)


def test_the_looks_slides_write_nothing_above_the_map() -> None:
    """
    A slide of the look keeps every row above the bottom of the map clear, even with
    rows enough to shrink its letters.
    """
    pyramid_map = PyramidMap(theme=THEME)
    slide = PyramidPointSlide(
        label="Why?",
        point="A point long enough that it has to break over more than one line.",
        rows=(),
        theme=THEME,
        clear_above=pyramid_map.clear_below,
    )
    frame = slide.frame_at(moment=timedelta(0)).pixels

    assert (frame[: round(pyramid_map.clear_below)] == bytes_of(THEME.page)).all()
    assert not (frame[round(pyramid_map.clear_below) :] == bytes_of(THEME.page)).all()
