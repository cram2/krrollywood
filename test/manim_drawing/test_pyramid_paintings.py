"""
Tests for :mod:`krrollywood.pyramid_paintings`: a pyramid drawn as animated scenes, one
beat per line, and made into a video.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import numpy as np
import pytest

from krrollywood.animation import AnimatedScene, BeatSchedule
from krrollywood.cache import SceneCache
from krrollywood.encoding import EncoderPreset, H264Encoder, VideoFile
from krrollywood.frame import Resolution
from krrollywood.manim_drawing import ManimRenderer, ManimRenderQuality
from krrollywood.manim_paintings import CardText
from krrollywood.narration import NarratedLine
from krrollywood.production import VideoProduction
from krrollywood.pyramid_map import PyramidMap
from krrollywood.pyramid_paintings import ManimPyramidCards, ManimPyramidLook
from krrollywood.pyramid_storyboard import PyramidNarrative
from krrollywood.theme import PredefinedVideoTheme
from krrollywood.timeline import TimelineStyle

from ..test_pyramid_storyboard import RUN_TABLE, VOICE, small_pyramid

FRAMES_PER_SECOND = 10
"""
A rate low enough to keep the rendering quick.
"""


def look(*, cache_root: Path) -> ManimPyramidLook:
    """
    :param cache_root: Where the scenes keep their frames.
    :return: The animated look, drawn quickly in the dark theme.
    """
    return ManimPyramidLook(
        voice=VOICE,
        pause=timedelta(seconds=0.2),
        theme=PredefinedVideoTheme.DARK,
        cache=SceneCache(name="test_pyramid", root=cache_root),
        quality=ManimRenderQuality.LOW,
        frames_per_second=FRAMES_PER_SECOND,
    )


@pytest.fixture(scope="module")
def cache_root(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """
    Where the scenes keep their frames, shared so each is drawn once.
    """
    return tmp_path_factory.mktemp("pyramid_cache")


def production(*, cache_root: Path) -> VideoProduction:
    """
    :param cache_root: Where the scenes keep their frames.
    :return: The small pyramid told in the animated look by the test voice.
    """
    return VideoProduction(
        storyboard=PyramidNarrative(
            pyramid=small_pyramid(), look=look(cache_root=cache_root)
        ).storyboard(),
        voice=VOICE,
        timeline_style=TimelineStyle(frames_per_second=FRAMES_PER_SECOND),
        encoder=H264Encoder(preset=EncoderPreset.FAST),
    )


@pytest.fixture(scope="module")
def made(tmp_path_factory: pytest.TempPathFactory, cache_root: Path) -> VideoFile:
    """
    The small pyramid made into an animated video, once.
    """
    return production(cache_root=cache_root).written_to(
        path=tmp_path_factory.mktemp("animated_pyramid") / "pyramid.mp4"
    )


# %% the scenes


def test_every_scene_but_the_exhibit_is_animated_over_its_own_lines(
    cache_root: Path,
) -> None:
    """
    Each scene the look draws is paced by the very lines said over it.
    """
    scenes = production(cache_root=cache_root).storyboard.scenes

    assert scenes[5].role_taker is RUN_TABLE
    for number, scene in enumerate(scenes):
        if number == 5:
            continue
        assert isinstance(scene.role_taker, AnimatedScene)
        assert scene.role_taker.lines == scene.lines


def test_a_pyramid_is_made_into_an_animated_video_as_long_as_its_narration(
    made: VideoFile, cache_root: Path
) -> None:
    """
    Every scene plays one beat per line, or it would raise, and the video lasts as
    long as its narrated timeline within a frame and a half.
    """
    narrated = production(cache_root=cache_root).narrated_timeline()

    assert made.resolution == Resolution.standard()
    assert made.duration.total_seconds() == pytest.approx(
        narrated.duration.total_seconds(), abs=1.5 / FRAMES_PER_SECOND
    )


# %% the frames kept


def test_two_paintings_of_one_kind_over_equal_beats_are_kept_apart() -> None:
    """
    The cache tells apart two scenes drawn by one painting over beats of the same
    lengths, so neither is shown the other's frames.
    """
    schedule = BeatSchedule.from_lines(
        lines=(NarratedLine(written="One beat."),),
        voice=VOICE,
        pause=timedelta(seconds=0.2),
    )

    def key(words: str) -> str:
        """
        :param words: What the one card says.
        :return: What its drawing is kept under.
        """
        return ManimRenderer(
            painting=ManimPyramidCards(
                heading="Why?", cards=(CardText(heading="1", body=(words,)),)
            )
        ).cache_key(
            schedule=schedule,
            resolution=Resolution.standard(),
            frames_per_second=FRAMES_PER_SECOND,
        )

    assert key("It pours.") != key("It spills.")
    assert key("It pours.") == key("It pours.")


# %% the map


def test_a_recap_with_a_map_keeps_clear_of_it_and_of_the_frames_edges(
    cache_root: Path,
) -> None:
    """
    With a map, the cards stay below it, and a closing line too long for one row is
    made small enough to stay inside the frame.
    """
    pyramid_map = PyramidMap(theme=PredefinedVideoTheme.DARK)
    mapped = replace(look(cache_root=cache_root), pyramid_map=pyramid_map)
    pyramid = small_pyramid()
    long_answer = replace(
        pyramid,
        governing_thought=replace(
            pyramid.governing_thought,
            statement="Let it pour for every guest at every table, since it spills "
            "nothing and keeps them waiting no longer than a person would.",
        ),
    )
    closing = tuple(
        NarratedLine(written=idea.statement)
        for idea in (*long_answer.key_line.ideas, long_answer.governing_thought)
    )
    scene = mapped.recap(pyramid=long_answer, lines=closing)
    page = np.array(list(PredefinedVideoTheme.DARK.page.to_red_green_blue_bytes()))
    heading_bottom = 60
    stage = int(Resolution.standard().stage_height)

    for share in (0.3, 0.6, 0.999):
        frame = scene.frame_at(moment=scene.duration * share).pixels.astype(int)
        above_map = frame[heading_bottom : round(pyramid_map.clear_below)]
        edges = np.concatenate([frame[:stage, :8], frame[:stage, -8:]], axis=1)
        assert (np.abs(above_map - page).max(axis=-1) < 24).all()
        assert (np.abs(edges - page).max(axis=-1) < 24).all()
