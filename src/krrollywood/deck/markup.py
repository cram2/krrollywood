"""
The inline markup of slide text.

A span ``{x:text}`` styles *text* by the letter ``x`` (see :class:`MarkupStyle`); spans
do not nest, and ``}}`` inside a span stands for one closing brace of its text.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from enum import StrEnum

from krrood.patterns.classproperty import classproperty
from krrood_image.color import Color

from krrollywood.code import Token
from krrollywood.deck.style import DeckTheme, PredefinedDeckTheme
from krrollywood.lettering import FontRole

# %% styled text


@dataclass(kw_only=True, frozen=True)
class TextRun:
    """
    A stretch of text in one style.
    """

    text: str
    """
    The characters of the run.
    """

    color: Color
    """
    The text colour.
    """

    bold: bool = False
    """
    Whether the run is set in bold.
    """

    italic: bool = False
    """
    Whether the run is set in italics.
    """

    font_role: FontRole = FontRole.SANS_SERIF
    """
    Which of the deck typeface's fonts the run is set in.
    """


class MarkupStyle(StrEnum):
    """
    The styles of a markup span, by the letter that opens it.
    """

    ALERT = "a"
    """
    In the alert colour.
    """

    BOLD = "b"
    """
    Bold.
    """

    ITALIC = "i"
    """
    Italics.
    """

    MONOSPACE = "m"
    """
    Monospaced, for code.
    """

    STRUCTURE = "s"
    """
    Bold in the accent colour.
    """

    SYMBOL = "y"
    """
    The symbol font, for glyphs the sans-serif font lacks.
    """

    TODO = "t"
    """
    Bold in the to-do colour.
    """

    CODE_KEYWORD = "k"
    """
    Code: a word of the language.
    """

    CODE_STRING = "l"
    """
    Code: a quoted string.
    """

    CODE_COMMENT = "c"
    """
    Code: a comment, also in italics.
    """

    CODE_NUMBER = "n"
    """
    Code: a number.
    """

    CODE_CALL = "f"
    """
    Code: a name being called.
    """

    CODE_CLASS = "o"
    """
    Code: a capitalised name, a class.
    """

    CODE_NAME = "v"
    """
    Code: any other name.
    """

    CODE_PUNCTUATION = "p"
    """
    Code: anything else, such as an operator or a parenthesis.
    """

    @property
    def token(self) -> Token | None:
        """
        The kind of code piece this style sets, monospaced in the colour
        :meth:`Token.color` gives it; ``None`` for a style that is not one of code.
        """
        return {
            MarkupStyle.CODE_KEYWORD: Token.KEYWORD,
            MarkupStyle.CODE_STRING: Token.STRING,
            MarkupStyle.CODE_COMMENT: Token.COMMENT,
            MarkupStyle.CODE_NUMBER: Token.NUMBER,
            MarkupStyle.CODE_CALL: Token.CALL,
            MarkupStyle.CODE_CLASS: Token.CLASS,
            MarkupStyle.CODE_NAME: Token.NAME,
            MarkupStyle.CODE_PUNCTUATION: Token.PUNCTUATION,
        }.get(self)

    @classmethod
    def from_token(cls, *, token: Token) -> MarkupStyle:
        """
        :param token: A kind of code piece.
        :return: The style a piece of that kind is set in.
        """
        return next(style for style in cls if style.token is token)

    def apply(self, *, run: TextRun, theme: DeckTheme) -> TextRun:
        """
        :param run: The run as the surrounding text styles it.
        :param theme: The theme of the deck the run is drawn in.
        :return: The run in this style.
        """
        if self.token is not None:
            return replace(
                run,
                color=self.token.color(theme=theme),
                italic=run.italic or self.token is Token.COMMENT,
                font_role=FontRole.MONOSPACE,
            )
        match self:
            case MarkupStyle.ALERT:
                return replace(run, color=theme.alert)
            case MarkupStyle.BOLD:
                return replace(run, bold=True)
            case MarkupStyle.ITALIC:
                return replace(run, italic=True)
            case MarkupStyle.MONOSPACE:
                return replace(run, font_role=FontRole.MONOSPACE)
            case MarkupStyle.STRUCTURE:
                return replace(run, color=theme.accent, bold=True)
            case MarkupStyle.SYMBOL:
                return replace(run, font_role=FontRole.SYMBOL)
            case MarkupStyle.TODO:
                return replace(run, color=theme.todo, bold=True)


# %% parsing


@dataclass(kw_only=True, frozen=True)
class Markup:
    """
    A string of markup with the style of the text around its spans.
    """

    text: str
    """
    The markup.
    """

    color: Color = field(default_factory=lambda: PredefinedDeckTheme.UNI_BREMEN.text)
    """
    The colour of the text outside colouring spans.
    """

    bold: bool = False
    """
    Whether all of the text is set in bold.
    """

    @classproperty
    def span_pattern(cls) -> re.Pattern[str]:
        """
        The pattern of one span: its style letter and its text, with closing braces
        doubled.
        """
        return re.compile(rf"\{{([{''.join(MarkupStyle)}]):((?:\}}\}}|[^}}])*)\}}")

    def runs(self, *, theme: DeckTheme) -> list[TextRun]:
        """
        :param theme: The theme of the deck the text is drawn in, which colours its
            spans.
        :return: The text split into runs, in order.
        """
        surrounding_style = TextRun(text="", color=self.color, bold=self.bold)
        runs = []
        position = 0
        for span in Markup.span_pattern.finditer(self.text):
            if span.start() > position:
                plain_text = self.text[position : span.start()]
                runs.append(replace(surrounding_style, text=plain_text))
            styled = replace(surrounding_style, text=span.group(2).replace("}}", "}"))
            style = MarkupStyle(span.group(1))
            runs.append(style.apply(run=styled, theme=theme))
            position = span.end()
        if position < len(self.text):
            runs.append(replace(surrounding_style, text=self.text[position:]))
        return runs
