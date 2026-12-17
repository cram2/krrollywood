"""
Tests for :mod:`krrollywood.deck.narrated`: a lecture deck as a narrated video, each
slide its rendered page, its speaker notes said over it.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import numpy as np

from krrollywood.cache import SceneCache
from krrollywood.deck.deck import Deck
from krrollywood.deck.elements import Box
from krrollywood.deck.geometry import Rectangle
from krrollywood.deck.narrated import DeckPage, NarratedDeck
from krrollywood.deck.pyramid import PyramidDeckLook
from krrollywood.deck.slides import PlainSlide
from krrollywood.deck.style import PredefinedDeckTheme
from krrollywood.encoding import VideoFile
from krrollywood.frame import Resolution
from krrollywood.narration import NarratedLine
from krrollywood.pyramid_slides import PyramidSlideLook
from krrollywood.pyramid_storyboard import PyramidNarrative
from test.deck.conftest import Resource
from test.deck.test_pyramid import small_pyramid

RESOLUTION = Resolution.standard()

# %% the speaker notes as narration


def test_each_paragraph_of_the_notes_is_one_line() -> None:
    """
    The notes are said paragraph by paragraph, a paragraph's line breaks as spaces.
    """
    slide = PlainSlide(notes="It pours.\n\nIt spills\nnothing.\n\n\n  And it is quick. ")

    assert NarratedDeck.lines_of(slide=slide) == (
        NarratedLine(written="It pours."),
        NarratedLine(written="It spills nothing."),
        NarratedLine(written="And it is quick."),
    )


def test_the_to_do_is_not_said() -> None:
    """
    What is still to be done on a slide is in its speaker notes, but not narrated.
    """
    slide = PlainSlide(notes="It pours.", todo="Add the table of runs.")

    assert NarratedDeck.lines_of(slide=slide) == (NarratedLine(written="It pours."),)


def test_a_slide_without_notes_is_held_in_silence() -> None:
    """
    A slide nothing is said over is a scene without lines, held for the least time.
    """
    narrated = NarratedDeck(
        deck=Deck(title="silent", author="test", slides=[PlainSlide()]),
        least_held_for=timedelta(seconds=2),
    )

    (scene,) = narrated.scenes()

    assert scene.lines == ()
    assert scene.role_taker.duration == timedelta(seconds=2)


# %% the pages as pictures


def test_every_slide_is_a_scene_showing_its_page_on_the_stage() -> None:
    """
    The page is fitted above the subtitle band, centred, and drawn as the PDF draws
    it: here a red box in the middle of a page of the deck theme's colour.
    """
    theme = PredefinedDeckTheme.UNI_BREMEN
    box = Box(
        area=Rectangle(left=5.0, top=2.5, width=3.333, height=2.5),
        fill=theme.accent,
        outline=None,
    )
    deck = Deck(
        title="box",
        author="test",
        slides=[PlainSlide(items=[box], notes="A box.")],
        theme=theme,
    )
    narrated = NarratedDeck(deck=deck, resolution=RESOLUTION)

    (scene,) = narrated.scenes()
    frame = scene.role_taker.frame_at(moment=timedelta(0)).pixels

    assert isinstance(scene.role_taker, DeckPage)
    assert frame.shape == RESOLUTION.shape
    page_color = np.array(list(deck.theme.page.to_red_green_blue_bytes()))
    assert np.abs(frame[5, RESOLUTION.width // 2].astype(int) - page_color).max() <= 2
    accent = np.array(list(deck.theme.accent.to_red_green_blue_bytes()))
    middle = frame[round(RESOLUTION.stage_height / 2), RESOLUTION.width // 2]
    assert np.abs(middle.astype(int) - accent).max() <= 2
    below_stage = frame[RESOLUTION.height - 5, RESOLUTION.width // 2]
    assert np.abs(below_stage.astype(int) - page_color).max() <= 2


def test_a_slides_video_plays_in_its_place_and_holds_the_slide(
    video_deck: Deck,
) -> None:
    """
    The movie of a video on a slide plays where its poster is, and the slide is held
    at least until it has ended.
    """
    narrated = NarratedDeck(
        deck=video_deck, resolution=RESOLUTION, least_held_for=timedelta(0)
    )
    movie = VideoFile(path=Resource.BLUE_SQUARE_VIDEO)

    (scene,) = narrated.scenes()
    page = scene.role_taker
    (playing,) = page.videos

    assert page.duration == movie.duration
    first = page.frame_at(moment=timedelta(0)).pixels
    last = page.frame_at(moment=movie.duration).pixels
    area = playing.area
    shown_first = first[area.top : area.bottom, area.left : area.right]
    shown_last = last[area.top : area.bottom, area.left : area.right]
    assert not np.array_equal(shown_first, shown_last)
    assert np.array_equal(
        np.delete(first, np.s_[area.top : area.bottom], axis=0),
        np.delete(last, np.s_[area.top : area.bottom], axis=0),
    )


# %% a pyramid's deck says what its video says


def test_a_pyramids_deck_says_what_the_pyramids_video_says(tmp_path: Path) -> None:
    """
    A deck drawn from a pyramid, narrated, says the same lines over the same parts as
    the pyramid's own video.
    """
    look = PyramidDeckLook(exhibits=SceneCache(name="exhibits", root=tmp_path))
    deck = look.deck(pyramid=small_pyramid(), title="Pouring", author="test")
    told = PyramidNarrative(pyramid=small_pyramid(), look=PyramidSlideLook()).scenes()

    narrated = NarratedDeck(deck=deck).storyboard()

    assert [scene.lines for scene in narrated.scenes] == [
        scene.lines for scene in told
    ]


def test_the_storyboard_pauses_as_the_deck_is_narrated() -> None:
    """
    The storyboard keeps the pause the narrated deck is given.
    """
    narrated = NarratedDeck(
        deck=Deck(title="pause", author="test", slides=[PlainSlide(notes="A.")]),
        pause=timedelta(seconds=0.8),
    )

    assert narrated.storyboard().pause == timedelta(seconds=0.8)



def test_the_to_do_note_is_not_shown() -> None:
    """
    What is still to be done on a slide is drawn on its page in the deck, but not shown
    in the video.
    """
    plain = NarratedDeck(deck=Deck(title="t", author="test", slides=[PlainSlide()]))
    with_todo = NarratedDeck(
        deck=Deck(title="t", author="test", slides=[PlainSlide(todo="Add a table.")])
    )

    (shown,) = with_todo.pictures()
    (expected,) = plain.pictures()

    assert np.array_equal(shown.pixels, expected.pixels)
