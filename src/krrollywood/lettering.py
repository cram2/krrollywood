"""
The fonts videos and decks set text in, and where their files are found: the same
files on every machine that has them, whichever medium sets the text.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from enum import Enum, auto
from pathlib import Path

import matplotlib
from krrood.patterns.path_enumeration import PathEnumeration
from PIL import ImageFont
from typing_extensions import Self

from krrollywood.environment import EnvironmentVariable
from krrollywood.exceptions import MissingFontFile

# %% variants


@dataclass(frozen=True)
class FontVariantStyle:
    """
    The weight and slant of one file of a font family.
    """

    bold: bool
    """
    Whether the variant is bold.
    """

    italic: bool
    """
    Whether the variant is italic.
    """


class FontVariant(FontVariantStyle, Enum):
    """
    The four files of a font family.
    """

    REGULAR = False, False
    """
    Upright, normal weight.
    """

    BOLD = True, False
    """
    Upright, bold.
    """

    ITALIC = False, True
    """
    Italic, normal weight.
    """

    BOLD_ITALIC = True, True
    """
    Italic, bold.
    """

    @classmethod
    def styled(cls, *, bold: bool, italic: bool) -> FontVariant:
        """
        :param bold: Whether the text is bold.
        :param italic: Whether the text is italic.
        :return: The variant text of that weight and slant is set in.
        """
        return next(
            variant
            for variant in cls
            if variant.bold == bold and variant.italic == italic
        )


@dataclass(frozen=True)
class FileSuffixes:
    """
    What follows a family's file stem in the file of each variant.
    """

    regular: str
    """
    The suffix of the regular file.
    """

    bold: str
    """
    The suffix of the bold file.
    """

    italic: str
    """
    The suffix of the italic file.
    """

    bold_italic: str
    """
    The suffix of the bold italic file.
    """

    def suffix(self, *, variant: FontVariant) -> str:
        """
        :param variant: A variant.
        :return: What follows the file stem in its file.
        """
        return {
            FontVariant.REGULAR: self.regular,
            FontVariant.BOLD: self.bold,
            FontVariant.ITALIC: self.italic,
            FontVariant.BOLD_ITALIC: self.bold_italic,
        }[variant]


class FileNaming(FileSuffixes, Enum):
    """
    The ways font families name the files of their variants.
    """

    LIBERATION = "-Regular", "-Bold", "-Italic", "-BoldItalic"
    """
    ``LiberationSans-Regular.ttf``, ``LiberationSans-Bold.ttf`` and so on.
    """

    DEJAVU = "", "-Bold", "-Oblique", "-BoldOblique"
    """
    ``DejaVuSans.ttf``, ``DejaVuSans-Bold.ttf`` and so on.
    """


# %% families


@dataclass(frozen=True)
class FontFamily:
    """
    A font family, named as it is installed and as its files are.
    """

    family_name: str
    """
    The name the family is installed under, such as ``Liberation Sans``.
    """

    file_stem: str
    """
    What the names of the family's files start with, such as ``LiberationSans``.
    """

    file_naming: FileNaming
    """
    How the files of the variants are named.
    """

    def font_name(self, *, variant: FontVariant) -> str:
        """
        :param variant: A variant.
        :return: The name of its file without the extension, which a PDF registers the
            variant under.
        """
        return self.file_stem + self.file_naming.suffix(variant=variant)

    def file_name(self, *, variant: FontVariant) -> str:
        """
        :param variant: A variant.
        :return: The name of its file.
        """
        return f"{self.font_name(variant=variant)}.ttf"


class PredefinedFontFamily(FontFamily, Enum):
    """
    The font families the predefined typefaces set text in.
    """

    DEJAVU_SANS = "DejaVu Sans", "DejaVuSans", FileNaming.DEJAVU
    """
    A sans-serif family with many symbols, which matplotlib ships.
    """

    DEJAVU_SANS_MONO = "DejaVu Sans Mono", "DejaVuSansMono", FileNaming.DEJAVU
    """
    The monospaced DejaVu family, which matplotlib ships.
    """

    LIBERATION_SANS = "Liberation Sans", "LiberationSans", FileNaming.LIBERATION
    """
    A sans-serif family metric compatible with Arial.
    """

    LIBERATION_MONO = "Liberation Mono", "LiberationMono", FileNaming.LIBERATION
    """
    A monospaced family metric compatible with Courier New.
    """


# %% finding the files


class FontDirectory(PathEnumeration):
    """
    The directories font files are looked for in by default, in order: the fonts
    matplotlib ships, which every machine has, and then the directories Debian and
    Ubuntu install the Liberation and DejaVu fonts in.
    """

    MATPLOTLIB = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    """
    The DejaVu fonts matplotlib ships.
    """

    LIBERATION = Path("/usr/share/fonts/truetype/liberation")
    """
    Where ``fonts-liberation`` installs Liberation Sans and Mono.
    """

    DEJAVU = Path("/usr/share/fonts/truetype/dejavu")
    """
    Where ``fonts-dejavu-core`` installs DejaVu.
    """


@dataclass(frozen=True, kw_only=True)
class FontFiles:
    """
    Where font files are looked for: the directories are searched in order, by file
    name, so the first that holds a file decides which file is used.
    """

    directories: tuple[Path, ...] = field(default_factory=lambda: tuple(FontDirectory))
    """
    The directories searched, in order; by default those of :class:`FontDirectory`.
    """

    @classmethod
    def from_environment(cls) -> Self:
        """
        :return: The directories :attr:`EnvironmentVariable.FONT_DIRECTORIES` lists,
            followed by those of :class:`FontDirectory`.
        """
        return cls(
            directories=EnvironmentVariable.FONT_DIRECTORIES.directories()
            + tuple(FontDirectory)
        )

    def path(self, *, family: FontFamily, variant: FontVariant) -> Path:
        """
        :param family: A font family.
        :param variant: One of its variants.
        :return: The variant's file in the first directory that holds it.
        :raises MissingFontFile: If no directory holds it.
        """
        file_name = family.file_name(variant=variant)
        for directory in self.directories:
            candidate = directory / file_name
            if candidate.is_file():
                return candidate
        raise MissingFontFile(file_name=file_name, directories=self.directories)


# %% typefaces


@dataclass(frozen=True, kw_only=True)
class Font:
    """
    A font text is set in: the family whose files draw it, and the installed font an
    editable document, such as a PowerPoint file, names for it.
    """

    family: FontFamily
    """
    The family whose files set the text in pictures and PDFs.
    """

    installed_name: str
    """
    The installed font a PowerPoint file names, which the family's files stand in for.
    """


class FontRole(Enum):
    """
    What a stretch of text is set in a font for.
    """

    SANS_SERIF = auto()
    """
    Running text, headings and labels.
    """

    MONOSPACE = auto()
    """
    Code.
    """

    SYMBOL = auto()
    """
    Mathematical symbols and arrows that the sans-serif font may lack.
    """


@dataclass(frozen=True)
class FaceStyle:
    """
    The font and the variant of it a face is set in.
    """

    role: FontRole
    """
    Which of a typeface's fonts the face is set in.
    """

    variant: FontVariant
    """
    Which variant of that font.
    """


class FontFace(FaceStyle, Enum):
    """
    The faces a video sets text in.
    """

    REGULAR = FontRole.SANS_SERIF, FontVariant.REGULAR
    """
    Running text.
    """

    BOLD = FontRole.SANS_SERIF, FontVariant.BOLD
    """
    Headings and values that stand out.
    """

    MONO = FontRole.MONOSPACE, FontVariant.REGULAR
    """
    Code.
    """


@dataclass(frozen=True, kw_only=True)
class Typeface:
    """
    The fonts text is set in, one for each role.
    """

    sans_serif: Font
    """
    The font of running text, headings and labels.
    """

    monospace: Font
    """
    The font of code.
    """

    symbol: Font
    """
    The font of symbols and arrows.
    """

    def font(self, *, role: FontRole) -> Font:
        """
        :param role: A role.
        :return: The font this typeface sets it in.
        """
        return {
            FontRole.SANS_SERIF: self.sans_serif,
            FontRole.MONOSPACE: self.monospace,
            FontRole.SYMBOL: self.symbol,
        }[role]

    def image_font(
        self, *, face: FontFace, size: int, files: FontFiles
    ) -> ImageFont.FreeTypeFont:
        """
        :param face: Which face.
        :param size: The size in pixels.
        :param files: Where the font files are found.
        :return: The face at that size, to write on a picture.
        :raises MissingFontFile: If the face's file is not found.
        """
        family = self.font(role=face.role).family
        return ImageFont.truetype(files.path(family=family, variant=face.variant), size)


class PredefinedTypeface(Typeface, Enum):
    """
    The typefaces a video or a deck can take without choosing its own fonts; each
    member is the typeface itself.
    """

    def __new__(cls, typeface: Typeface) -> Self:
        """
        Create a member that is its own value, as an enum of frozen dataclasses needs.
        """
        member = object.__new__(cls)
        object.__setattr__(member, "_value_", member)
        return member

    def __init__(self, typeface: Typeface) -> None:
        """
        :param typeface: The typeface the member is, whose fields it takes.
        """
        Typeface.__init__(
            self,
            **{
                attribute.name: getattr(typeface, attribute.name)
                for attribute in fields(Typeface)
            },
        )

    DEJAVU = Typeface(
        sans_serif=Font(
            family=PredefinedFontFamily.DEJAVU_SANS, installed_name="DejaVu Sans"
        ),
        monospace=Font(
            family=PredefinedFontFamily.DEJAVU_SANS_MONO,
            installed_name="DejaVu Sans Mono",
        ),
        symbol=Font(
            family=PredefinedFontFamily.DEJAVU_SANS, installed_name="DejaVu Sans"
        ),
    )
    """
    DejaVu, which matplotlib ships, so text is set the same on every machine: the
    fonts of videos.
    """

    LIBERATION = Typeface(
        sans_serif=Font(
            family=PredefinedFontFamily.LIBERATION_SANS, installed_name="Arial"
        ),
        monospace=Font(
            family=PredefinedFontFamily.LIBERATION_MONO, installed_name="Courier New"
        ),
        symbol=Font(
            family=PredefinedFontFamily.DEJAVU_SANS, installed_name="Cambria Math"
        ),
    )
    """
    Liberation Sans and Mono, which stand in for Arial and Courier New, with DejaVu
    Sans for symbols, which stands in for Cambria Math: the fonts of lecture decks.
    """
