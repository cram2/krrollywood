"""
Code cut into pieces coloured as an editor would, and lines of Python written on a
frame in those colours; a deck's code blocks take their pieces and colours from here too.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from difflib import SequenceMatcher
from enum import StrEnum

from pygments.lexer import Lexer
from pygments.lexers import PythonLexer, get_lexer_by_name
from pygments.token import Comment, Keyword, Name, Number, Operator, String
from krrood_image.coordinates import ImagePoint
from krrood_image.color import Color
from typing_extensions import TYPE_CHECKING, Sequence


from krrood_image.coordinates import ImageBox
from krrood_image.image import ColorImage
from krrollywood.lettering import FontFace
from krrollywood.theme import PredefinedVideoTheme, Theme, VideoTheme
from krrollywood.typesetting import Anchor, Typesetting

if TYPE_CHECKING:
    from pygments.token import _TokenType


class Token(StrEnum):
    """
    The kinds of piece a line of Python is coloured by.
    """

    CALL = "call"
    """
    A name followed by a parenthesis.
    """

    CLASS = "class"
    """
    A capitalised name.
    """

    STRING = "string"
    """
    A quoted string.
    """

    NUMBER = "number"
    """
    A number.
    """

    KEYWORD = "keyword"
    """
    A word of the language itself, such as ``for``, ``in`` or ``None``.
    """

    COMMENT = "comment"
    """
    A comment.
    """

    NAME = "name"
    """
    Any other name.
    """

    PUNCTUATION = "punctuation"
    """
    Anything else.
    """

    @classmethod
    def from_lexed_piece(cls, *, kind: _TokenType, text: str, following: str) -> Token:
        """
        :param kind: What the lexer took a piece of a line for.
        :param text: The piece.
        :param following: The piece after it that is not a space, if any.
        :return: The kind of piece it is coloured by: a name is a class when it is
            capitalised, unless the language takes it for a variable, and a call when a
            parenthesis follows it.
        """
        if kind in String:
            return cls.STRING
        if kind in Number:
            return cls.NUMBER
        if kind in Comment:
            return cls.COMMENT
        if kind in Keyword or kind in Operator.Word:
            return cls.KEYWORD
        if kind not in Name:
            return cls.PUNCTUATION
        if text[0].isupper() and kind not in Name.Variable:
            return cls.CLASS
        return cls.CALL if following.startswith("(") else cls.NAME

    def color(self, *, theme: Theme) -> Color:
        """
        :param theme: The theme the code is drawn in.
        :return: What pieces of this kind are written in: names in the theme's text
            colour, punctuation in its muted one, every other kind in its syntax colour.
        """
        match self:
            case Token.CALL:
                return theme.syntax.call
            case Token.CLASS:
                return theme.syntax.class_name
            case Token.STRING:
                return theme.syntax.string
            case Token.NUMBER:
                return theme.syntax.number
            case Token.KEYWORD:
                return theme.syntax.keyword
            case Token.COMMENT:
                return theme.syntax.comment
            case Token.NAME:
                return theme.text
            case Token.PUNCTUATION:
                return theme.muted


@dataclass(frozen=True, kw_only=True)
class LineSpan:
    """
    A stretch of a line.
    """

    first: int
    """
    The index of its first character.
    """

    after_last: int
    """
    The index of the character after its last.
    """


@dataclass(frozen=True, kw_only=True)
class CodePiece:
    """
    One piece of a line of code with the kind it is coloured by.
    """

    text: str
    """
    The characters of the piece.
    """

    token: Token
    """
    The kind of piece it is.
    """


def python_lexer() -> Lexer:
    """
    :return: A lexer of Python that keeps the code's line breaks as they are.
    """
    return PythonLexer(stripnl=False, ensurenl=False)


@dataclass(frozen=True, kw_only=True)
class SourceCode:
    """
    Code of one language, lexed as a whole and cut into lines of pieces.
    """

    text: str
    """
    The code, its lines separated by line breaks.
    """

    lexer: Lexer = field(default_factory=python_lexer, compare=False, repr=False)
    """
    What cuts the code into the pieces of its language.
    """

    @classmethod
    def in_language(cls, *, text: str, language: str) -> SourceCode:
        """
        :param text: The code.
        :param language: The Pygments name of its language, such as ``python``.
        :return: The code, lexed as that language.
        """
        return cls(
            text=text,
            lexer=get_lexer_by_name(language, stripnl=False, ensurenl=False),
        )

    @property
    def lines(self) -> list[list[CodePiece]]:
        """
        Every line of the code cut into pieces of the kind each is coloured by, joined
        where neighbours share a kind. The whole code is lexed at once, so a string
        across lines stays a string, and with a closing line break, which C needs to
        end a comment on the last line.
        """
        lexed = list(self.lexer.get_tokens(self.text + "\n"))
        following = ""
        kinds: list[Token] = []
        for kind, text in reversed(lexed):
            kinds.append(
                Token.from_lexed_piece(kind=kind, text=text, following=following)
            )
            if not text.isspace():
                following = text
        lines: list[list[CodePiece]] = [[]]
        for (_, text), token in zip(lexed, reversed(kinds)):
            for index, part in enumerate(text.split("\n")):
                if index > 0:
                    lines.append([])
                if not part:
                    continue
                pieces = lines[-1]
                if pieces and pieces[-1].token is token:
                    pieces[-1] = CodePiece(text=pieces[-1].text + part, token=token)
                else:
                    pieces.append(CodePiece(text=part, token=token))
        lines.pop()
        return lines


@dataclass(frozen=True, kw_only=True)
class CodeLine:
    """
    One line of Python.
    """

    text: str
    """
    The line.
    """

    lexer: Lexer = field(default_factory=python_lexer, compare=False, repr=False)
    """
    What cuts the line into the pieces of the language.
    """

    @property
    def pieces(self) -> list[CodePiece]:
        """
        The line cut into pieces, each with the kind it is coloured by; neighbouring
        pieces of one kind are one piece.
        """
        return SourceCode(text=self.text, lexer=self.lexer).lines[0]

    def changed_spans(self, *, earlier: CodeLine) -> list[LineSpan]:
        """
        :param earlier: The line before this one.
        :return: The stretches of this line that differ from the earlier one: what a
            reader comparing the two would find changed, piece by piece.
        """
        before = [piece.text for piece in earlier.pieces]
        after = [piece.text for piece in self.pieces]
        starts = [0]
        for text in after:
            starts.append(starts[-1] + len(text))
        return [
            LineSpan(first=starts[first], after_last=starts[after_last])
            for tag, _, _, first, after_last in SequenceMatcher(
                a=before, b=after, autojunk=False
            ).get_opcodes()
            if tag != "equal" and after_last > first
        ]


@dataclass(frozen=True, kw_only=True)
class CodeTypesetting:
    """
    How a line of Python is written on a frame: in the mono face, coloured piece by
    piece as an editor would, with any stretch a reader is pointed to marked behind it.
    """

    size: int = 22
    """
    The height of the letters, in pixels.
    """

    theme: VideoTheme = PredefinedVideoTheme.NEUTRAL
    """
    What the pieces are coloured in, what a marked stretch is filled behind with, and
    the mono font.
    """

    @property
    def face(self) -> Typesetting:
        """
        The mono face at this size, in the theme's text colour.
        """
        return self.theme.typesetting(size=self.size, face=FontFace.MONO)

    def written(
        self,
        *,
        frame: ColorImage,
        line: CodeLine,
        at: ImagePoint,
        marked: Sequence[LineSpan] = (),
    ) -> ColorImage:
        """
        :param frame: The frame written on.
        :param line: The line.
        :param at: Where its left middle goes, in pixels.
        :param marked: The stretches of the line marked behind, if any.
        :return: A copy of the frame with the line written on it.
        """
        x, y = float(at.x), float(at.y)
        for span in marked:
            left = x + self.text_width(text=line.text[: span.first])
            right = x + self.text_width(text=line.text[: span.after_last])
            frame = frame.filled(
                around=ImageBox.from_corner_and_size(
                    left=left - 3,
                    top=y - self.size * 0.62,
                    width=right - left + 6,
                    height=self.size * 1.24,
                ),
                color=self.theme.marker,
            )
        for piece in line.pieces:
            if not piece.text.isspace():
                coloured = Typesetting(
                    size=self.size,
                    face=FontFace.MONO,
                    color=piece.token.color(theme=self.theme),
                    typeface=self.theme.typeface,
                )
                frame = coloured.written(
                    frame=frame,
                    text=piece.text,
                    at=ImagePoint(x=x, y=y),
                    anchor=Anchor.LEFT_MIDDLE,
                )
            x += self.face.text_width(text=piece.text)
        return frame

    def text_width(self, *, text: str) -> float:
        """
        :param text: A stretch of one line.
        :return: How many pixels wide it is set.
        """
        return self.face.text_width(text=text)
