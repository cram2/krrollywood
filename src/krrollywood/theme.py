"""
The colours a video and a lecture deck are drawn in, and the fonts of a video.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from enum import Enum

from krrood_image.color import Color
from krrood_image.image import ColorImage
from typing_extensions import Self

from krrollywood.frame import Resolution
from krrollywood.lettering import FontFace, PredefinedTypeface, Typeface
from krrollywood.typesetting import Typesetting


@dataclass(frozen=True, kw_only=True)
class SyntaxColors:
    """
    What the kinds of piece of a line of code are written in, as an editor colours them;
    names take the theme's text colour, punctuation its muted one.
    """

    call: Color
    """
    A name being called.
    """

    class_name: Color
    """
    A capitalised name: a class.
    """

    string: Color
    """
    A quoted string.
    """

    number: Color
    """
    A number.
    """

    keyword: Color
    """
    A word of the language itself.
    """

    comment: Color
    """
    A comment.
    """


@dataclass(frozen=True, kw_only=True)
class Theme:
    """
    The colours a video's scenes and a deck's slides alike are drawn in, so a video can
    match a lecture by sharing them; the hues a piece gives its own subjects are its own
    to choose, as :class:`Color` values.
    """

    page: Color
    """
    What a slide is drawn on.
    """

    text: Color
    """
    What text is written in on the page.
    """

    muted: Color
    """
    What secondary text is written in.
    """

    hairline: Color
    """
    What rules and frames are drawn in.
    """

    panel: Color
    """
    What a panel standing off the page is filled with.
    """

    marker: Color
    """
    What a highlighter leaves behind a stretch of code that a reader is pointed to.
    """

    accent: Color
    """
    The one colour that marks what to look at, such as a title, or how far a video has
    played.
    """

    alert: Color
    """
    What a warning is written in.
    """

    syntax: SyntaxColors
    """
    What code is coloured in.
    """


@dataclass(frozen=True, kw_only=True)
class VideoTheme(Theme):
    """
    The colours and fonts every scene of a video draws in, so its scenes look like one
    piece.
    """

    typeface: Typeface = PredefinedTypeface.DEJAVU
    """
    The fonts text is set in.
    """

    @property
    def footage_text(self) -> Color:
        """
        What text is written in over footage, whatever the theme: white, on footage
        darkened under it.
        """
        return Color.from_hexadecimal(hexadecimal_color="#FFFFFF")

    @property
    def footage_badge(self) -> Color:
        """
        What a badge over footage is filled with, whatever the theme.
        """
        return Color.from_hexadecimal(hexadecimal_color="#1F2328")

    def blank_page(self, *, resolution: Resolution) -> ColorImage:
        """
        :param resolution: The size of the frame.
        :return: An empty page of that size.
        """
        return ColorImage.uniform(resolution=resolution, color=self.page)

    def typesetting(
        self, *, size: int, face: FontFace = FontFace.REGULAR
    ) -> Typesetting:
        """
        :param size: The height of the letters, in pixels.
        :param face: The face they are set in.
        :return: Text of that size and face, set in this theme's text colour and fonts.
        """
        return Typesetting(
            size=size, face=face, color=self.text, typeface=self.typeface
        )


class PredefinedVideoTheme(VideoTheme, Enum):
    """
    The themes a video can take without choosing its own colours; each member is the
    theme itself.
    """

    def __new__(cls, theme: VideoTheme) -> Self:
        """
        Create a member that is its own value, as an enum of frozen dataclasses needs.
        """
        member = object.__new__(cls)
        object.__setattr__(member, "_value_", member)
        return member

    def __init__(self, theme: VideoTheme) -> None:
        """
        :param theme: The theme the member is, whose fields it takes.
        """
        VideoTheme.__init__(
            self,
            **{
                attribute.name: getattr(theme, attribute.name)
                for attribute in fields(VideoTheme)
            },
        )

    NEUTRAL = VideoTheme(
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
    )
    """
    Dark text on a white page, in greys, with an orange accent: the default.
    """

    DARK = VideoTheme(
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
    )
    """
    Light text on a near-black page with an orange accent: the look of an
    explainer video.
    """

    UNI_BREMEN = VideoTheme(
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
        typeface=PredefinedTypeface.LIBERATION,
    )
    """
    Black text on a white page with the University of Bremen's structure
    blue as the accent, set in Liberation: the look of its lecture decks, so a video
    can match a lecture.
    """
