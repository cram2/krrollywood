"""
Tests for :mod:`krrollywood.lettering`: the fonts a typeface sets each face in, and
where their files are found.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest
from matplotlib import font_manager

from krrollywood.environment import EnvironmentVariable
from krrollywood.exceptions import MissingFontFile
from krrollywood.lettering import (
    FontDirectory,
    FontFace,
    FontFiles,
    FontRole,
    FontVariant,
    PredefinedFontFamily,
    PredefinedTypeface,
)

FONT_SIZE = 20


@pytest.fixture
def font_files(monkeypatch: pytest.MonkeyPatch) -> FontFiles:
    """
    The font files found where no environment variable points elsewhere.
    """
    monkeypatch.delenv(EnvironmentVariable.FONT_DIRECTORIES, raising=False)
    return FontFiles.from_environment()


# %% the files of a family


def test_families_name_the_files_of_their_variants() -> None:
    """
    Liberation and DejaVu name their variants' files each in their own way.
    """
    liberation = PredefinedFontFamily.LIBERATION_SANS
    dejavu = PredefinedFontFamily.DEJAVU_SANS
    assert liberation.file_name(variant=FontVariant.REGULAR) == (
        "LiberationSans-Regular.ttf"
    )
    assert liberation.file_name(variant=FontVariant.BOLD_ITALIC) == (
        "LiberationSans-BoldItalic.ttf"
    )
    assert dejavu.file_name(variant=FontVariant.REGULAR) == "DejaVuSans.ttf"
    assert dejavu.file_name(variant=FontVariant.ITALIC) == "DejaVuSans-Oblique.ttf"


def test_a_variant_is_found_by_its_weight_and_slant() -> None:
    """
    Bold, upright text is set in the bold variant.
    """
    assert FontVariant.styled(bold=True, italic=False) is FontVariant.BOLD


# %% finding the files


def test_the_files_of_a_video_are_those_matplotlib_finds(
    font_files: FontFiles,
) -> None:
    """
    By default a video's faces are set in the DejaVu files matplotlib ships, the
    files matplotlib itself finds for them, so text looks the same on every machine.
    """
    typeface = PredefinedTypeface.DEJAVU
    for face in FontFace:
        family = typeface.font(role=face.role).family
        found = font_manager.findfont(
            font_manager.FontProperties(
                family=family.family_name,
                weight="bold" if face.variant.bold else "normal",
            ),
            fallback_to_default=False,
        )
        assert font_files.path(family=family, variant=face.variant) == Path(found)


def test_matplotlib_s_fonts_are_searched_before_the_system_s(
    font_files: FontFiles,
) -> None:
    """
    Without the environment variable, the default directories are searched in their
    enumeration's order, matplotlib's first.
    """
    assert font_files.directories == tuple(FontDirectory)
    assert font_files.directories[0] == FontDirectory.MATPLOTLIB


def test_the_named_directories_are_searched_first(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    A file in a directory :attr:`EnvironmentVariable.FONT_DIRECTORIES` names is used
    rather than the default one of the same name.
    """
    family = PredefinedFontFamily.DEJAVU_SANS
    default = FontFiles().path(family=family, variant=FontVariant.REGULAR)
    own = tmp_path / "own"
    own.mkdir()
    shutil.copy(default, own / default.name)
    monkeypatch.setenv(
        EnvironmentVariable.FONT_DIRECTORIES,
        os.pathsep.join([str(tmp_path / "empty"), str(own)]),
    )
    files = FontFiles.from_environment()
    assert files.path(family=family, variant=FontVariant.REGULAR) == own / default.name


def test_a_missing_font_file_is_reported(tmp_path: Path) -> None:
    """
    A file no directory holds is reported with its name and the directories searched.
    """
    files = FontFiles(directories=(tmp_path,))
    with pytest.raises(MissingFontFile) as raised:
        files.path(
            family=PredefinedFontFamily.LIBERATION_MONO, variant=FontVariant.BOLD
        )
    assert raised.value.file_name == "LiberationMono-Bold.ttf"
    assert raised.value.directories == (tmp_path,)


# %% typefaces


def test_a_typeface_sets_each_face_in_its_own_font(font_files: FontFiles) -> None:
    """
    The regular, bold and mono faces each load the font and style the typeface names
    for them.
    """
    typeface = PredefinedTypeface.DEJAVU

    def name(face: FontFace) -> tuple[str, str]:
        """
        :return: The family and style the file of *face* reports.
        """
        return typeface.image_font(
            face=face, size=FONT_SIZE, files=font_files
        ).getname()

    assert name(FontFace.REGULAR) == ("DejaVu Sans", "Book")
    assert name(FontFace.BOLD) == ("DejaVu Sans", "Bold")
    assert name(FontFace.MONO) == ("DejaVu Sans Mono", "Book")


def test_a_face_is_set_at_the_size_asked_for(font_files: FontFiles) -> None:
    """
    The font is loaded at the letter height asked for.
    """
    size = 31
    font = PredefinedTypeface.DEJAVU.image_font(
        face=FontFace.REGULAR, size=size, files=font_files
    )
    assert font.size == size


def test_lecture_decks_name_the_fonts_their_files_stand_in_for() -> None:
    """
    The Liberation typeface sets text in Liberation and DejaVu files, and names Arial,
    Courier New and Cambria Math in a PowerPoint file.
    """
    typeface = PredefinedTypeface.LIBERATION
    assert {
        role: (
            typeface.font(role=role).family,
            typeface.font(role=role).installed_name,
        )
        for role in FontRole
    } == {
        FontRole.SANS_SERIF: (PredefinedFontFamily.LIBERATION_SANS, "Arial"),
        FontRole.MONOSPACE: (PredefinedFontFamily.LIBERATION_MONO, "Courier New"),
        FontRole.SYMBOL: (PredefinedFontFamily.DEJAVU_SANS, "Cambria Math"),
    }
