"""
The themes, bullets and alignments of a lecture deck.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from enum import Enum, IntEnum, StrEnum

from krrood.patterns.classproperty import classproperty
from krrood_image.color import Color
from typing_extensions import Self

from krrollywood.deck.geometry import Length
from krrollywood.lettering import PredefinedTypeface, Typeface
from krrollywood.theme import SyntaxColors, Theme

# %% themes


@dataclass(frozen=True, kw_only=True)
class DeckTheme(Theme):
    """
    The colours and fonts a deck's slides are drawn in: the colours every theme has, so
    a deck can match a video, those only a deck draws, and the fonts of its text.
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

    typeface: Typeface = PredefinedTypeface.LIBERATION
    """
    The fonts the deck's text is set in.
    """


class PredefinedDeckTheme(DeckTheme, Enum):
    """
    The themes a deck can take without choosing its own colours and fonts; each member
    is the theme itself.
    """

    def __new__(cls, theme: DeckTheme) -> Self:
        """
        Create a member that is its own value, as an enum of frozen dataclasses needs.
        """
        member = object.__new__(cls)
        object.__setattr__(member, "_value_", member)
        return member

    def __init__(self, theme: DeckTheme) -> None:
        """
        :param theme: The theme the member is, whose fields it takes.
        """
        DeckTheme.__init__(
            self,
            **{
                attribute.name: getattr(theme, attribute.name)
                for attribute in fields(DeckTheme)
            },
        )

    UNI_BREMEN = DeckTheme(
        page=Color.from_hexadecimal(hexadecimal_color="#FFFFFF"),
        text=Color.from_hexadecimal(hexadecimal_color="#000000"),
        muted=Color.from_hexadecimal(hexadecimal_color="#6B6B6B"),
        hairline=Color.from_hexadecimal(hexadecimal_color="#C8C8C8"),
        panel=Color.from_hexadecimal(hexadecimal_color="#F3F3F3"),
        marker=Color.from_hexadecimal(hexadecimal_color="#FFF1B8"),
        accent=Color.from_hexadecimal(hexadecimal_color="#144F78"),
        alert=Color.from_hexadecimal(hexadecimal_color="#8C021F"),
        syntax=SyntaxColors(
            call=Color.from_hexadecimal(hexadecimal_color="#00627A"),
            class_name=Color.from_hexadecimal(hexadecimal_color="#00627A"),
            string=Color.from_hexadecimal(hexadecimal_color="#067D17"),
            number=Color.from_hexadecimal(hexadecimal_color="#1750EB"),
            keyword=Color.from_hexadecimal(hexadecimal_color="#0033B3"),
            comment=Color.from_hexadecimal(hexadecimal_color="#8C8C8C"),
        ),
        band=Color.from_hexadecimal(hexadecimal_color="#ABDBF4"),
        faded_accent=Color.from_hexadecimal(hexadecimal_color="#B4C6D6"),
        divider_heading=Color.from_hexadecimal(hexadecimal_color="#44546A"),
        todo=Color.from_hexadecimal(hexadecimal_color="#C2410C"),
        diagram_line=Color.from_hexadecimal(hexadecimal_color="#555555"),
        diagram_label=Color.from_hexadecimal(hexadecimal_color="#444444"),
        typeface=PredefinedTypeface.LIBERATION,
    )
    """
    The look of the University of Bremen's lecture decks, in the colours of the video
    theme :attr:`~krrollywood.theme.PredefinedVideoTheme.UNI_BREMEN`, so a video can
    match a lecture, and in the fonts that stand in for Arial and Courier New.
    """

    NEUTRAL = DeckTheme(
        page=Color.from_hexadecimal(hexadecimal_color="#FFFFFF"),
        text=Color.from_hexadecimal(hexadecimal_color="#1F2328"),
        muted=Color.from_hexadecimal(hexadecimal_color="#6B7280"),
        hairline=Color.from_hexadecimal(hexadecimal_color="#CFD4DC"),
        panel=Color.from_hexadecimal(hexadecimal_color="#F6F7F9"),
        marker=Color.from_hexadecimal(hexadecimal_color="#FFEE8C"),
        accent=Color.from_hexadecimal(hexadecimal_color="#C85A19"),
        alert=Color.from_hexadecimal(hexadecimal_color="#B42318"),
        syntax=SyntaxColors(
            call=Color.from_hexadecimal(hexadecimal_color="#1D4ED8"),
            class_name=Color.from_hexadecimal(hexadecimal_color="#6D28D9"),
            string=Color.from_hexadecimal(hexadecimal_color="#15803D"),
            number=Color.from_hexadecimal(hexadecimal_color="#B45309"),
            keyword=Color.from_hexadecimal(hexadecimal_color="#BE123C"),
            comment=Color.from_hexadecimal(hexadecimal_color="#6B7280"),
        ),
        band=Color.from_hexadecimal(hexadecimal_color="#F1D6C5"),
        faded_accent=Color.from_hexadecimal(hexadecimal_color="#ECC5AF"),
        divider_heading=Color.from_hexadecimal(hexadecimal_color="#374151"),
        todo=Color.from_hexadecimal(hexadecimal_color="#7C3AED"),
        diagram_line=Color.from_hexadecimal(hexadecimal_color="#4B5563"),
        diagram_label=Color.from_hexadecimal(hexadecimal_color="#374151"),
        typeface=PredefinedTypeface.LIBERATION,
    )
    """
    Dark text on a white page, in greys, with an orange accent, in the colours of the
    video theme :attr:`~krrollywood.theme.PredefinedVideoTheme.NEUTRAL`.
    """

    DARK = DeckTheme(
        page=Color.from_hexadecimal(hexadecimal_color="#0D1117"),
        text=Color.from_hexadecimal(hexadecimal_color="#E6EDF3"),
        muted=Color.from_hexadecimal(hexadecimal_color="#8B949E"),
        hairline=Color.from_hexadecimal(hexadecimal_color="#6E7681"),
        panel=Color.from_hexadecimal(hexadecimal_color="#161B22"),
        marker=Color.from_hexadecimal(hexadecimal_color="#4D3F12"),
        accent=Color.from_hexadecimal(hexadecimal_color="#F0883E"),
        alert=Color.from_hexadecimal(hexadecimal_color="#F85149"),
        syntax=SyntaxColors(
            call=Color.from_hexadecimal(hexadecimal_color="#5B8DEF"),
            class_name=Color.from_hexadecimal(hexadecimal_color="#BC8CFF"),
            string=Color.from_hexadecimal(hexadecimal_color="#3FB97A"),
            number=Color.from_hexadecimal(hexadecimal_color="#E3B341"),
            keyword=Color.from_hexadecimal(hexadecimal_color="#FF7B72"),
            comment=Color.from_hexadecimal(hexadecimal_color="#8B949E"),
        ),
        band=Color.from_hexadecimal(hexadecimal_color="#462F21"),
        faded_accent=Color.from_hexadecimal(hexadecimal_color="#7E4C2A"),
        divider_heading=Color.from_hexadecimal(hexadecimal_color="#C9D1D9"),
        todo=Color.from_hexadecimal(hexadecimal_color="#D2A8FF"),
        diagram_line=Color.from_hexadecimal(hexadecimal_color="#8B949E"),
        diagram_label=Color.from_hexadecimal(hexadecimal_color="#C9D1D9"),
        typeface=PredefinedTypeface.LIBERATION,
    )
    """
    Light text on a near-black page with an orange accent, in the colours of the video
    theme :attr:`~krrollywood.theme.PredefinedVideoTheme.DARK`.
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
