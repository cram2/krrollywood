"""
Tests for the Claude Code plugin in ``claude-plugin``: its manifests find the skill, its
``SKILL.md`` is generated from ``agent_skills.py``, and the video file it shows makes a
video.
"""

from __future__ import annotations

import json
import runpy
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
from krrood.development_tools.agents.instructions import SkillInstructions
from krrood.development_tools.agents.repository_files import (
    RepositoryInstructionsFile,
)
from krrood.development_tools.agents.rule_module import RuleModule
from krrood.development_tools.agents.skill import Skill

from krrollywood.encoding import EncoderPreset, H264Encoder
from krrollywood.production import VideoProduction
from krrollywood.pyramid import MintoPyramid
from krrollywood.speech import SoundLevel
from krrollywood.timeline import TimelineStyle

from .voices import EvenlyPacedTextToSpeech

REPOSITORY = Path(__file__).resolve().parent.parent
MARKETPLACE = REPOSITORY / ".claude-plugin" / "marketplace.json"
PLUGIN = REPOSITORY / "claude-plugin"
SKILL = PLUGIN / "skills" / "pyramid-video"
EXAMPLE = SKILL / "example_video.py"

FRAMES_PER_SECOND = 10
VOICE = EvenlyPacedTextToSpeech(
    time_per_word=timedelta(seconds=0.2),
    sample_rate=16_000,
    level=SoundLevel(decibels=-20.0),
)
"""
A voice at a rate an audio encoder takes, quiet enough not to clip.
"""

# %% the manifests


def test_the_marketplace_offers_the_plugin_in_the_repository() -> None:
    """
    The marketplace's one plugin is the folder ``claude-plugin``, whose own manifest
    names it alike.
    """
    marketplace = json.loads(MARKETPLACE.read_text())
    (entry,) = marketplace["plugins"]
    plugin = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())
    assert (REPOSITORY / entry["source"]).resolve() == PLUGIN
    assert entry["name"] == plugin["name"] == "krrollywood"


@pytest.fixture(scope="module")
def skill() -> type[Skill]:
    """
    The skill as ``agent_skills.py`` declares it. It names the animated look and the
    deck look, so it needs Manim and the ``deck`` extra.
    """
    pytest.importorskip("manim")
    pytest.importorskip("pptx")
    skills = RuleModule.import_from(
        directory=REPOSITORY, module_name=RepositoryInstructionsFile.PROJECT_SKILLS
    ).skills
    (declared,) = skills
    return declared


def test_the_skill_is_named_as_its_folder_in_the_plugin(skill: type[Skill]) -> None:
    """
    Claude Code finds a skill by its folder, inside the plugin's ``skills``.
    """
    assert skill.name == SKILL.name
    assert (REPOSITORY / skill.path).parent == SKILL


def test_the_skill_md_is_generated_from_the_declared_skill(skill: type[Skill]) -> None:
    """
    ``SKILL.md`` is what ``krrood skills`` writes from the declared skill, so it names
    the package's classes as they are now.
    """
    assert SkillInstructions(repository_root=REPOSITORY, skill=skill).is_current()


# %% the example video file


def test_the_example_builds_a_pyramid_without_making_a_video(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Run under another name than ``__main__``, the file builds its pyramid and leaves the
    video unmade, whether or not a video it made before lies next to it.
    """
    made: list[Path] = []
    monkeypatch.setattr(
        VideoProduction,
        "written_to",
        lambda self, *, path: made.append(path),
    )
    example = runpy.run_path(str(EXAMPLE), run_name="example")
    assert isinstance(example["pyramid"](), MintoPyramid)
    assert made == []


def test_the_example_makes_a_video_as_long_as_its_narration(tmp_path: Path) -> None:
    """
    The example's production, told by the test voice and encoded quickly, makes a video
    as long as its narrated timeline within a frame and a half.
    """
    example = runpy.run_path(str(EXAMPLE), run_name="example")
    production = replace(
        example["production"](voice=VOICE),
        timeline_style=TimelineStyle(frames_per_second=FRAMES_PER_SECOND),
        encoder=H264Encoder(preset=EncoderPreset.FAST),
    )
    made = production.written_to(path=tmp_path / "example.mp4")
    assert made.duration.total_seconds() == pytest.approx(
        production.narrated_timeline().duration.total_seconds(),
        abs=1.5 / FRAMES_PER_SECOND,
    )
