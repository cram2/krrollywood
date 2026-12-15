"""
The themes, typefaces, bullets and alignments of a lecture deck.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from enum import Enum, IntEnum, StrEnum

from krrood.patterns.classproperty import classproperty
from krrood_image.color import Color

from krrollywood.deck.geometry import Length
from krrollywood.theme import PredefinedVideoTheme, Theme

# %% colours


@dataclass(frozen=True, kw_only=True)
class DeckTheme(Theme):
    """
    The colours a deck's slides are drawn in: those every theme has, so a deck can
    match a video, and those only a deck draws.
    """

    band: Color
    """
    The logo band of the title slide.
    """

    faded_accent: Color
    """
    The entries of the inactive sections in a table of contents.
    """

    divider_heading: Color
    """
    The heading of a section divider slide.
    """

    todo: Color
    """
    The text and outline of a to-do note.
    """

    diagram_line: Color
    """
    Diagram arrows and captions.
    """

    diagram_label: Color
    """
    Diagram labels.
    """

    @classmethod
    def matching(
        cls,
        *,
        theme: Theme,
        band: Color,
        faded_accent: Color,
        divider_heading: Color,
        todo: Color,
        diagram_line: Color,
        diagram_label: Color,
    ) -> DeckTheme:
        """
        :param theme: The theme, such as a video's, whose colours the deck shares.
        :return: A deck theme in the colours of *theme*, with the given colours for
            what only a deck draws.
        """
        shared = {color.name: getattr(theme, color.name) for color in fields(Theme)}
        return cls(
            **shared,
            band=band,
            faded_accent=faded_accent,
            divider_heading=divider_heading,
            todo=todo,
            diagram_line=diagram_line,
            diagram_label=diagram_label,
        )


class PredefinedDeckTheme(Enum):
    """
    The themes a deck can take without choosing its own colours.
    """

    UNI_BREMEN = DeckTheme.matching(
        theme=PredefinedVideoTheme.UNI_BREMEN.value,
        band=Color.from_hexadecimal(hexadecimal_color="#ABDBF4"),
        faded_accent=Color.from_hexadecimal(hexadecimal_color="#B4C6D6"),
        divider_heading=Color.from_hexadecimal(hexadecimal_color="#44546A"),
        todo=Color.from_hexadecimal(hexadecimal_color="#C2410C"),
        diagram_line=Color.from_hexadecimal(hexadecimal_color="#555555"),
        diagram_label=Color.from_hexadecimal(hexadecimal_color="#444444"),
    )
    """
    The look of the University of Bremen's lecture decks, in the colours of the video
    theme :attr:`~krrollywood.theme.PredefinedVideoTheme.UNI_BREMEN`, so a video can
    match a lecture.
    """


# %% typefaces


@dataclass(frozen=True)
class FontNames:
    """
    The names one typeface has in each output format.
    """

    power_point: str
    """
    The font a PowerPoint file names.
    """

    pdf: str
    """
    The font family a PDF embeds, metric compatible with :attr:`power_point`.
    """


class Typeface(FontNames, Enum):
    """
    The typefaces text is set in.
    """

    SANS_SERIF = "Arial", "LiberationSans"
    """
    Body text.
    """

    MONOSPACE = "Courier New", "LiberationMono"
    """
    Code.
    """

    SYMBOL = "Cambria Math", "DejaVuSans"
    """
    Mathematical symbols and arrows that the sans-serif face lacks.
    """


# %% alignment


class Alignment(StrEnum):
    """
    The horizontal alignment of a paragraph or a table column.
    """

    LEFT = "left"
    """
    Flush with the left edge.
    """

    CENTER = "center"
    """
    Centred between the edges.
    """

    RIGHT = "right"
    """
    Flush with the right edge.
    """


class VerticalAnchor(StrEnum):
    """
    Where the text of a frame sits when it is shorter than the frame.
    """

    TOP = "top"
    """
    At the top edge.
    """

    MIDDLE = "middle"
    """
    Centred between the top and the bottom edge.
    """

    BOTTOM = "bottom"
    """
    At the bottom edge.
    """


class Rotation(IntEnum):
    """
    The rotation of a box, in degrees clockwise.
    """

    NONE = 0
    """
    Upright.
    """

    READING_UPWARD = 270
    """
    Text that reads from bottom to top.
    """


# %% bullets


@dataclass(kw_only=True, frozen=True)
class BulletOffsets:
    """
    The horizontal offsets of a bulleted paragraph from the left edge of its frame.
    """

    bullet: float
    """
    The offset of the bullet character, in inch.
    """

    text: float
    """
    The offset of the text, in inch.
    """


@dataclass(frozen=True)
class BulletStyle:
    """
    How the bullet of one nesting depth looks.
    """

    depth: int
    """
    The nesting depth, starting at zero for the outermost level.
    """

    character: str
    """
    The bullet character.
    """

    relative_size: float
    """
    The size of the bullet character as a fraction of the font size of the text.
    """


class BulletLevel(BulletStyle, Enum):
    """
    The nesting levels of bulleted paragraphs.
    """

    FIRST = 0, "▶", 0.6
    """
    The outermost level, with a triangle in the accent colour.
    """

    SECOND = 1, "–", 1.0
    """
    The second level, with an en dash.
    """

    THIRD = 2, "•", 1.0
    """
    The third level, with a round bullet.
    """

    @classproperty
    def indentation_step_in_ems(cls) -> float:
        """
        How far each level is indented further than the one above it, in font sizes.
        """
        return 1.25

    def color(self, *, theme: DeckTheme) -> Color:
        """
        :param theme: The theme of the deck the bullet is drawn in.
        :return: The colour of the bullet character: the accent at the outermost
            level, the text colour below it.
        """
        if self is BulletLevel.FIRST:
            return theme.accent
        return theme.text

    def offsets(self, *, font_size: float) -> BulletOffsets:
        """
        :param font_size: The font size of the paragraph, in points.
        :return: Where the bullet and the text of a paragraph at this level start.
        """
        step = font_size / Length.points_per_inch * BulletLevel.indentation_step_in_ems
        return BulletOffsets(bullet=self.depth * step, text=(self.depth + 1) * step)
