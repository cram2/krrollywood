"""
Tests of parsing the inline markup into styled runs.
"""

from __future__ import annotations

from krrollywood.deck.markup import Markup, TextRun
from krrollywood.deck.style import DeckColor, Typeface

# %% spans


def test_plain_text_is_one_run_in_the_surrounding_style():
    """
    Text without spans keeps the surrounding colour in a single run.
    """
    markup = Markup(text="plain", color=DeckColor.ACCENT)
    assert markup.runs() == [TextRun(text="plain", color=DeckColor.ACCENT)]


def test_spans_split_the_text_into_styled_runs():
    """
    Each span becomes its own run between the plain runs around it.
    """
    markup = Markup(text="a {b:bold} and {m:code}!")
    assert markup.runs() == [
        TextRun(text="a ", color=DeckColor.TEXT),
        TextRun(text="bold", color=DeckColor.TEXT, bold=True),
        TextRun(text=" and ", color=DeckColor.TEXT),
        TextRun(text="code", color=DeckColor.TEXT, typeface=Typeface.MONOSPACE),
        TextRun(text="!", color=DeckColor.TEXT),
    ]


def test_colouring_spans_override_the_surrounding_colour():
    """
    Alert, structure and to-do spans replace the surrounding colour.
    """
    markup = Markup(text="{a:alert}{s:structure}{t:todo}", color=DeckColor.MUTED)
    assert [(run.color, run.bold) for run in markup.runs()] == [
        (DeckColor.ALERT, False),
        (DeckColor.ACCENT, True),
        (DeckColor.TODO, True),
    ]


def test_bold_markup_makes_every_run_bold():
    """
    Bold markup applies to plain runs and to spans alike.
    """
    markup = Markup(text="x {i:y}", bold=True)
    assert all(run.bold for run in markup.runs())


def test_unknown_style_letters_stay_literal_text():
    """
    Braces with a letter that is no style are kept as they are.
    """
    markup = Markup(text="{q:not a span}")
    assert markup.runs() == [TextRun(text="{q:not a span}", color=DeckColor.TEXT)]


def test_doubled_closing_brace_is_a_literal_brace_inside_a_span():
    """
    Inside a span, ``}}`` stands for one closing brace and does not end the span.
    """
    markup = Markup(text="{m:x}}}!")
    assert markup.runs() == [
        TextRun(text="x}", color=DeckColor.TEXT, typeface=Typeface.MONOSPACE),
        TextRun(text="!", color=DeckColor.TEXT),
    ]
