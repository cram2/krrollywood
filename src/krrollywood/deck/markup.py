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

from krrollywood.deck.style import DeckPalette, Typeface
from krrollywood.theme import VideoTheme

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

    typeface: Typeface = Typeface.SANS_SERIF
    """
    The typeface the run is set in.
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
    The symbol typeface, for glyphs the sans-serif face lacks.
    """

    TODO = "t"
    """
    Bold in the to-do colour.
    """

    CODE_KEYWORD = "k"
    """
    Monospaced in the keyword colour.
    """

    CODE_STRING = "l"
    """
    Monospaced in the string colour.
    """

    CODE_COMMENT = "c"
    """
    Monospaced italics in the comment colour.
    """

    CODE_NUMBER = "n"
    """
    Monospaced in the number colour.
    """

    CODE_NAME = "f"
    """
    Monospaced in the colour of built-in and function names.
    """

    def apply(
        self, *, run: TextRun, theme: VideoTheme, palette: DeckPalette
    ) -> TextRun:
        """
        :param run: The run as the surrounding text styles it.
        :param theme: The theme of the deck the run is drawn in.
        :param palette: The colours only that deck draws.
        :return: The run in this style.
        """
        match self:
            case MarkupStyle.ALERT:
                return replace(run, color=theme.alert)
            case MarkupStyle.BOLD:
                return replace(run, bold=True)
            case MarkupStyle.ITALIC:
                return replace(run, italic=True)
            case MarkupStyle.MONOSPACE:
                return replace(run, typeface=Typeface.MONOSPACE)
            case MarkupStyle.STRUCTURE:
                return replace(run, color=theme.accent, bold=True)
            case MarkupStyle.SYMBOL:
                return replace(run, typeface=Typeface.SYMBOL)
            case MarkupStyle.TODO:
                return replace(run, color=palette.todo, bold=True)
            case MarkupStyle.CODE_KEYWORD:
                return replace(
                    run, color=theme.syntax.keyword, typeface=Typeface.MONOSPACE
                )
            case MarkupStyle.CODE_STRING:
                return replace(
                    run, color=theme.syntax.string, typeface=Typeface.MONOSPACE
                )
            case MarkupStyle.CODE_COMMENT:
                return replace(
                    run,
                    color=theme.syntax.comment,
                    italic=True,
                    typeface=Typeface.MONOSPACE,
                )
            case MarkupStyle.CODE_NUMBER:
                return replace(
                    run, color=theme.syntax.number, typeface=Typeface.MONOSPACE
                )
            case MarkupStyle.CODE_NAME:
                return replace(
                    run, color=theme.syntax.call, typeface=Typeface.MONOSPACE
                )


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

    color: Color = field(default_factory=lambda: VideoTheme.uni_bremen().text)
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

    def runs(self, *, theme: VideoTheme, palette: DeckPalette) -> list[TextRun]:
        """
        :param theme: The theme of the deck the text is drawn in, which colours its
            spans.
        :param palette: The colours only that deck draws.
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
            runs.append(style.apply(run=styled, theme=theme, palette=palette))
            position = span.end()
        if position < len(self.text):
            runs.append(replace(surrounding_style, text=self.text[position:]))
        return runs
