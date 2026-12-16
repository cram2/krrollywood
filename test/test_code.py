"""
Tests for :mod:`krrollywood.code`: a line of Python cut into pieces, compared with an
earlier line, and written in colour.
"""

from __future__ import annotations


from krrood_image.coordinates import ImagePoint

from krrood_image.image import ColorImage
from krrollywood.code import (
    CodeLine,
    CodePiece,
    CodeTypesetting,
    LineSpan,
    SourceCode,
    Token,
)
from krrollywood.frame import Resolution
from krrollywood.lettering import FontFace
from krrollywood.theme import PredefinedVideoTheme
from krrollywood.typesetting import Typesetting

FRAME_SIZE = Resolution(width=600, height=100)
CODE_SIZE = 24
QUERY = 'an(entity(trial.episode).where(contains(name, "cube"), 3))'


def ink_colors(frame: ColorImage) -> set:
    """
    :return: The colours a frame holds, as bytes.
    """
    return {tuple(pixel) for pixel in frame.pixels.reshape(-1, 3)}


def test_a_line_of_code_comes_apart_into_calls_classes_names_strings_and_numbers() -> (
    None
):
    """
    Lexing a query sorts its pieces into the kinds they are coloured by, and the pieces
    join back into the line.
    """
    pieces = CodeLine(text=QUERY).pieces
    kinds = {piece.text: piece.token for piece in pieces}
    assert kinds["an"] is Token.CALL and kinds["where"] is Token.CALL
    assert kinds["trial"] is Token.NAME and kinds["episode"] is Token.NAME
    assert kinds['"cube"'] is Token.STRING and kinds["3"] is Token.NUMBER
    assert kinds["("] is Token.PUNCTUATION
    assert CodeLine(text="a(MotionEvent)").pieces[2].token is Token.CLASS
    assert "".join(piece.text for piece in pieces) == QUERY


def test_keywords_and_comments_are_pieces_of_their_own() -> None:
    """
    Words of the language, and a trailing comment, are each coloured as their kind.
    """
    kinds = {
        piece.text: piece.token
        for piece in CodeLine(text="for event in events:  # every event").pieces
    }
    assert kinds["for"] is Token.KEYWORD and kinds["in"] is Token.KEYWORD
    assert kinds["# every event"] is Token.COMMENT


def test_a_formatted_string_is_coloured_as_a_string_around_its_names() -> None:
    """
    The names inside an f-string's braces keep the colour of names.
    """
    kinds = {piece.text: piece.token for piece in CodeLine(text='f"{name}!"').pieces}
    assert kinds['f"{'] is Token.STRING and kinds['}!"'] is Token.STRING
    assert kinds["name"] is Token.NAME


def test_code_of_several_lines_is_lexed_once_so_a_string_across_lines_stays_a_string() -> (
    None
):
    """
    A docstring spanning lines is a string on each of its lines, and the pieces of each
    line join back into it.
    """
    text = 'def f():\n    """Two\n    lines."""\n    return Tick(1)'
    lines = SourceCode(text=text).lines
    assert ["".join(piece.text for piece in line) for line in lines] == text.split(
        "\n"
    )
    kinds = {piece.text.strip(): piece.token for line in lines for piece in line}
    assert kinds["lines.\"\"\""] is Token.STRING
    assert kinds["f"] is Token.CALL and kinds["Tick"] is Token.CLASS


def test_code_in_another_language_is_cut_by_that_language() -> None:
    """
    Prolog's capitalised variables are names, not classes, and its atoms followed by a
    parenthesis are calls.
    """
    (line,) = SourceCode.in_language(text="parent(X, bob).", language="prolog").lines
    kinds = {piece.text: piece.token for piece in line}
    assert kinds["X"] is Token.NAME
    assert kinds["parent"] is Token.CALL


def test_every_kind_of_piece_takes_its_colour_from_the_theme() -> None:
    """
    Names take the theme's text colour, punctuation its muted one, every other kind
    its syntax colour.
    """
    theme = PredefinedVideoTheme.DARK
    assert Token.NAME.color(theme=theme) == theme.text
    assert Token.PUNCTUATION.color(theme=theme) == theme.muted
    assert Token.CLASS.color(theme=theme) == theme.syntax.class_name
    assert Token.COMMENT.color(theme=theme) == theme.syntax.comment


def test_the_changed_spans_of_a_line_are_the_pieces_that_differ_from_the_earlier_line() -> (
    None
):
    """
    Comparing two versions of a line finds the pieces a reader would see change; an
    unchanged line has none and a new line changes whole.
    """
    before = CodeLine(text="    contains(tick.events, motion := a(MotionEvent)()),")
    after = CodeLine(text="    contains(tick.events, pickup := a(PickUpEvent)()),")
    spans = after.changed_spans(earlier=before)
    assert [after.text[span.first : span.after_last] for span in spans] == [
        "pickup",
        "PickUpEvent",
    ]
    assert after.changed_spans(earlier=after) == []
    new_line = CodeLine(text="a(Tick)()")
    assert new_line.changed_spans(earlier=CodeLine(text="")) == [
        LineSpan(first=0, after_last=len(new_line.text))
    ]


def test_coloured_code_is_as_wide_as_the_same_line_in_one_colour_and_carries_its_colours() -> (
    None
):
    """
    Colouring piece by piece does not move the letters, and each kind of piece shows
    in its own colour.
    """
    line = CodeLine(text='a(MotionEvent)("x")')
    code = CodeTypesetting(size=CODE_SIZE)
    assert code.text_width(text=line.text) == Typesetting(
        size=CODE_SIZE, face=FontFace.MONO
    ).text_width(text=line.text)
    blank = ColorImage.uniform(
        resolution=FRAME_SIZE, color=PredefinedVideoTheme.NEUTRAL.page
    )
    inks = ink_colors(code.written(frame=blank, line=line, at=ImagePoint(x=10, y=30)))
    for token in (Token.CLASS, Token.STRING, Token.CALL):
        assert tuple(token.color(theme=code.theme).to_red_green_blue_bytes()) in inks


def test_a_marked_stretch_of_code_is_filled_behind_in_the_marker_and_nothing_else_is() -> (
    None
):
    """
    The marker colour appears only when a stretch of the line is marked.
    """
    line = CodeLine(text="pickup := a(PickUpEvent)()")
    code = CodeTypesetting(size=CODE_SIZE)
    marker = tuple(code.theme.marker.to_red_green_blue_bytes())
    blank = ColorImage.uniform(resolution=FRAME_SIZE, color=code.theme.page)
    start = ImagePoint(x=10, y=30)
    marked = code.written(
        frame=blank, line=line, at=start, marked=[LineSpan(first=10, after_last=24)]
    )
    plain = code.written(frame=blank, line=line, at=start)
    assert marker in ink_colors(marked)
    assert marker not in ink_colors(plain)
    before_the_mark = int(10 + code.text_width(text=line.text[:2]) + 1)
    assert tuple(marked.pixels[30, before_the_mark]) != marker


def test_code_is_coloured_in_the_colours_of_its_theme() -> None:
    """
    The syntax colours come from the theme the code is written in, not from another.
    """
    dark = CodeTypesetting(size=CODE_SIZE, theme=PredefinedVideoTheme.DARK)
    neutral = CodeTypesetting(size=CODE_SIZE)
    line = CodeLine(text='Tick(name="pick")')
    written = dark.written(
        frame=dark.theme.blank_page(resolution=FRAME_SIZE),
        line=line,
        at=ImagePoint(x=10, y=30),
    )
    inks = ink_colors(written)
    assert tuple(Token.CLASS.color(theme=dark.theme).to_red_green_blue_bytes()) in inks
    assert tuple(Token.STRING.color(theme=dark.theme).to_red_green_blue_bytes()) in inks
    assert (
        tuple(Token.CLASS.color(theme=neutral.theme).to_red_green_blue_bytes())
        not in inks
    )


def test_a_comment_on_the_last_line_is_a_comment_in_a_language_that_ends_it_with_a_line_break() -> (
    None
):
    """
    C ends a comment at a line break, which the last line of code has none of.
    """
    (line,) = SourceCode.in_language(text="int x; // note", language="c").lines
    assert line[-1] == CodePiece(text="// note", token=Token.COMMENT)
