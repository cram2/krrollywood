"""
The colour roles, typefaces, bullets and alignments of a lecture deck.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, IntEnum, StrEnum

from krrood.patterns.classproperty import classproperty
from krrood_image.color import Color

from krrollywood.deck.geometry import Length
from krrollywood.theme import VideoTheme

# %% colours


@dataclass(frozen=True, kw_only=True)
class DeckPalette:
    """
    The colours only a deck draws, beside those of its
    :class:`~krrollywood.theme.VideoTheme`.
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
    def uni_bremen(cls) -> DeckPalette:
        """
        :return: The colours of the University of Bremen's lecture decks, to go with
            :meth:`~krrollywood.theme.VideoTheme.uni_bremen`.
        """
        return cls(
            band=Color.from_hexadecimal(hexadecimal_color="#ABDBF4"),
            faded_accent=Color.from_hexadecimal(hexadecimal_color="#B4C6D6"),
            divider_heading=Color.from_hexadecimal(hexadecimal_color="#44546A"),
            todo=Color.from_hexadecimal(hexadecimal_color="#C2410C"),
            diagram_line=Color.from_hexadecimal(hexadecimal_color="#555555"),
            diagram_label=Color.from_hexadecimal(hexadecimal_color="#444444"),
        )


class DeckColor(StrEnum):
    """
    What a part of a slide is drawn in, by its role; a deck resolves the role against
    its theme and palette when it is drawn.
    """

    PAGE = "page"
    """
    The page background and the default fill of boxes.
    """

    TEXT = "text"
    """
    Body text, outlines and table rules.
    """

    MUTED = "muted"
    """
    The inactive sections in the footer navigation.
    """

    HAIRLINE = "hairline"
    """
    The outline of a code block.
    """

    PANEL = "panel"
    """
    The fill of a code block.
    """

    MARKER = "marker"
    """
    The fill of a to-do note.
    """

    ACCENT = "accent"
    """
    The structure colour: titles, level-one bullets, the title bar and the footer rule.
    """

    ALERT = "alert"
    """
    Alerted text.
    """

    CODE_KEYWORD = "code_keyword"
    """
    Keywords and keyword constants in code.
    """

    CODE_STRING = "code_string"
    """
    String literals in code.
    """

    CODE_COMMENT = "code_comment"
    """
    Comments in code.
    """

    CODE_NUMBER = "code_number"
    """
    Number literals in code.
    """

    CODE_NAME = "code_name"
    """
    Built-in and function names in code.
    """

    BAND = "band"
    """
    The logo band of the title slide.
    """

    FADED_ACCENT = "faded_accent"
    """
    The entries of the inactive sections in a table of contents.
    """

    DIVIDER_HEADING = "divider_heading"
    """
    The heading of a section divider slide.
    """

    TODO = "todo"
    """
    The text and outline of a to-do note.
    """

    DIAGRAM_LINE = "diagram_line"
    """
    Diagram arrows and captions.
    """

    DIAGRAM_LABEL = "diagram_label"
    """
    Diagram labels.
    """

    def resolved(self, *, theme: VideoTheme, palette: DeckPalette) -> Color:
        """
        :param theme: The theme of the deck being drawn.
        :param palette: The colours only that deck draws.
        :return: The colour this role has in them.
        """
        match self:
            case DeckColor.PAGE:
                return theme.page
            case DeckColor.TEXT:
                return theme.text
            case DeckColor.MUTED:
                return theme.muted
            case DeckColor.HAIRLINE:
                return theme.hairline
            case DeckColor.PANEL:
                return theme.panel
            case DeckColor.MARKER:
                return theme.marker
            case DeckColor.ACCENT:
                return theme.accent
            case DeckColor.ALERT:
                return theme.alert
            case DeckColor.CODE_KEYWORD:
                return theme.syntax.keyword
            case DeckColor.CODE_STRING:
                return theme.syntax.string
            case DeckColor.CODE_COMMENT:
                return theme.syntax.comment
            case DeckColor.CODE_NUMBER:
                return theme.syntax.number
            case DeckColor.CODE_NAME:
                return theme.syntax.call
            case DeckColor.BAND:
                return palette.band
            case DeckColor.FADED_ACCENT:
                return palette.faded_accent
            case DeckColor.DIVIDER_HEADING:
                return palette.divider_heading
            case DeckColor.TODO:
                return palette.todo
            case DeckColor.DIAGRAM_LINE:
                return palette.diagram_line
            case DeckColor.DIAGRAM_LABEL:
                return palette.diagram_label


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

    color: DeckColor
    """
    The colour of the bullet character.
    """

    relative_size: float
    """
    The size of the bullet character as a fraction of the font size of the text.
    """


class BulletLevel(BulletStyle, Enum):
    """
    The nesting levels of bulleted paragraphs.
    """

    FIRST = 0, "▶", DeckColor.ACCENT, 0.6
    """
    The outermost level, with a triangle in the accent colour.
    """

    SECOND = 1, "–", DeckColor.TEXT, 1.0
    """
    The second level, with an en dash.
    """

    THIRD = 2, "•", DeckColor.TEXT, 1.0
    """
    The third level, with a round bullet.
    """

    @classproperty
    def indentation_step_in_ems(cls) -> float:
        """
        How far each level is indented further than the one above it, in font sizes.
        """
        return 1.25

    def offsets(self, *, font_size: float) -> BulletOffsets:
        """
        :param font_size: The font size of the paragraph, in points.
        :return: Where the bullet and the text of a paragraph at this level start.
        """
        step = font_size / Length.points_per_inch * BulletLevel.indentation_step_in_ems
        return BulletOffsets(bullet=self.depth * step, text=(self.depth + 1) * step)
