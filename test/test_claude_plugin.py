"""
Tests for the Claude Code plugin in ``claude-plugin``: its manifests find the skill, the
names the skill cites are krrollywood's, and the video file it shows makes a video.
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import pkgutil
import re
import runpy
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

import krrollywood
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

CITED_NAME = re.compile(r"`([a-z_]+(?:\.[A-Za-z_]\w*)+)")
"""
A dotted name in backticks, such as `pyramid.MintoPyramid`, up to anything that is not
part of a name, such as a call's parentheses.
"""

CITED_CLASS = re.compile(r"`([A-Z]\w*[a-z]\w*(?:\.[A-Za-z_]\w*)*)`")
"""
A class's name in backticks, alone or with what it holds, such as
`InductiveOrder.TIME`. A word in capitals alone, such as `TODO`, is not one.
"""


def frontmatter(*, document: Path) -> dict[str, str]:
    """
    :param document: A markdown file that starts with YAML frontmatter of plain lines.
    :return: Each key of the frontmatter and its value.
    """
    head = document.read_text().split("---")[1]
    pairs = (line.split(":", 1) for line in head.strip().splitlines())
    return {key.strip(): value.strip() for key, value in pairs}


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


def test_the_skill_is_named_as_its_folder_and_says_when_to_use_it() -> None:
    """
    Claude Code finds a skill by its folder and decides to use it by its description.
    """
    fields = frontmatter(document=SKILL / "SKILL.md")
    assert fields["name"] == SKILL.name
    assert "Minto pyramid" in fields["description"]


# %% what the skill cites


def cited_names() -> list[str]:
    """
    :return: Every dotted name the skill's documents cite whose first part is a module
        of krrollywood.
    """
    names = []
    for document in SKILL.glob("*.md"):
        for name in CITED_NAME.findall(document.read_text()):
            module = name.split(".")[0]
            if importlib.util.find_spec(f"krrollywood.{module}") is not None:
                names.append(name)
    return sorted(set(names))


def test_the_skill_cites_names_of_the_package() -> None:
    """
    The skill names the package's pyramid, its looks and its production, so the check
    of the names below has something to check.
    """
    assert "pyramid.MintoPyramid" in cited_names()
    assert "pyramid_slides.PyramidSlideLook" in cited_names()
    assert "pyramid_paintings.ManimPyramidLook" in cited_names()


@pytest.mark.parametrize("name", cited_names())
def test_every_name_the_skill_cites_is_in_the_package(name: str) -> None:
    """
    A name the package drops or renames fails here rather than in a video file the
    skill writes.
    """
    module_name, *attributes = name.split(".")
    if module_name == "pyramid_paintings":
        pytest.importorskip("manim")
    found = importlib.import_module(f"krrollywood.{module_name}")
    for attribute in attributes:
        found = getattr(found, attribute)


def package_names() -> dict[str, object]:
    """
    :return: Every name the package's modules define, with what it names. Modules that
        draw with Manim are left out where Manim is not installed.
    """
    names: dict[str, object] = {}
    for module_info in pkgutil.iter_modules(krrollywood.__path__):
        try:
            module = importlib.import_module(f"krrollywood.{module_info.name}")
        except ModuleNotFoundError as missing:
            if missing.name != "manim":
                raise
            continue
        names.update(vars(module))
    return names


def cited_classes() -> list[str]:
    """
    :return: Every class name the skill's documents cite without its module.
    """
    return sorted(
        {
            name
            for document in SKILL.glob("*.md")
            for name in CITED_CLASS.findall(document.read_text())
        }
    )


@pytest.mark.parametrize("name", cited_classes())
def test_every_class_the_skill_cites_alone_is_in_the_package(name: str) -> None:
    """
    A class named without its module, such as an exception the skill warns of, is one
    of the package's.
    """
    class_name, *attributes = name.split(".")
    names = package_names()
    if class_name not in names and importlib.util.find_spec("manim") is None:
        pytest.skip("the class may be in a module that draws with Manim")
    found = names[class_name]
    for attribute in attributes:
        found = getattr(found, attribute)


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
