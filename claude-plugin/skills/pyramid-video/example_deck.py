"""
A lecture deck that explains Minto's pyramid, built as one: what a pyramid is, and how
its introduction, its answer and the groups of ideas under it work.

Run ``python example_deck.py`` to write ``example_deck.pptx`` and ``example_deck.pdf``
next to it; it needs ``pip install krrollywood[deck]``.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from krrollywood.deck.assets import Asset
from krrollywood.deck.deck import Deck
from krrollywood.deck.pdf import PDFRenderer
from krrollywood.deck.power_point import PowerPointRenderer
from krrollywood.deck.pyramid import PyramidDeckLook
from krrollywood.deck.slides import Person, TitleSlide
from krrollywood.deck.style import PredefinedDeckTheme
from krrollywood.pyramid import (
    DeductiveGrouping,
    EvidencedIdea,
    InductiveGrouping,
    InductiveOrder,
    MintoPyramid,
    PyramidEvidence,
    PyramidExhibit,
    PyramidIntroduction,
    SummarisingIdea,
)
from krrollywood.slides import TabularDataRow, TabularDataSlide
from krrollywood.theme import PredefinedVideoTheme

AUDIENCE = "Students who write reports and give talks, and who have not met Minto."
"""
Who the deck is for: what they know already and what they are to do afterwards.
"""

THEME = PredefinedDeckTheme.UNI_BREMEN
"""
The colours and fonts every slide is drawn in.
"""

TELLING_ORDER = TabularDataSlide(
    title="A pyramid, told from the top down",
    rows=(
        TabularDataRow(row_name="The introduction", value="1st"),
        TabularDataRow(row_name="The answer and its key line", value="2nd"),
        TabularDataRow(row_name="Each group, in reading order", value="3rd"),
        TabularDataRow(row_name="The evidence of each idea", value="4th"),
        TabularDataRow(row_name="A recap", value="5th"),
    ),
    held_for=timedelta(seconds=2),
    theme=PredefinedVideoTheme.UNI_BREMEN,
)
"""
The table of the parts a pyramid is told in, shown with the fact it bears out.
"""


def pyramid() -> MintoPyramid:
    """
    :return: The message: the introduction, the answer on top and the ideas under it.
    """
    return MintoPyramid(
        introduction=PyramidIntroduction(
            situation="A report or a talk exists to get one message across.",
            complication="Told in the order its author found it, the message comes "
            "last, and the audience loses it on the way.",
            question="How do you build a message the audience gets at once?",
        ),
        governing_thought=SummarisingIdea(
            statement="Build it as a Minto pyramid: the answer on top, and under "
            "every point the ideas that support it.",
            support=InductiveGrouping(
                question="How does it work?",
                kind="parts",
                order=InductiveOrder.STRUCTURE,
                ideas=(
                    SummarisingIdea(
                        statement="An introduction leads the audience to the one "
                        "question the answer settles.",
                        support=InductiveGrouping(
                            question="What does it tell?",
                            kind="parts",
                            order=InductiveOrder.TIME,
                            ideas=(
                                EvidencedIdea(
                                    statement="The situation says what the audience "
                                    "already knows and agrees with.",
                                ),
                                EvidencedIdea(
                                    statement="The complication says what changed "
                                    "in that situation.",
                                ),
                                EvidencedIdea(
                                    statement="The question is the one that change "
                                    "makes the audience ask.",
                                ),
                            ),
                        ),
                    ),
                    SummarisingIdea(
                        statement="Telling the answer first keeps the audience with "
                        "every idea that follows.",
                        support=DeductiveGrouping(
                            question="Why first?",
                            ideas=(
                                EvidencedIdea(
                                    statement="An audience follows an idea most "
                                    "easily when it knows what the idea supports.",
                                ),
                                EvidencedIdea(
                                    statement="A pyramid is told from the top down, "
                                    "so its answer comes right after the "
                                    "introduction.",
                                    evidence=(
                                        PyramidExhibit(
                                            fact="krrollywood tells a pyramid in "
                                            "five parts, the answer second.",
                                            exhibit=TELLING_ORDER,
                                            source="krrollywood.pyramid_storyboard",
                                        ),
                                    ),
                                ),
                                EvidencedIdea(
                                    statement="The audience of a pyramid knows what "
                                    "each idea supports as it hears it.",
                                ),
                            ),
                        ),
                    ),
                    SummarisingIdea(
                        statement="Under every point, a group of ideas answers the "
                        "question the point raises.",
                        support=InductiveGrouping(
                            question="What makes a good group?",
                            kind="rules",
                            order=InductiveOrder.DEGREE,
                            ideas=(
                                EvidencedIdea(
                                    statement="The point sums up its group: it says "
                                    "what the ideas mean together.",
                                ),
                                EvidencedIdea(
                                    statement="A group holds at least two ideas, and "
                                    "no more than about five.",
                                    evidence=(
                                        PyramidEvidence(
                                            fact="krrollywood refuses a group of one "
                                            "idea.",
                                            source="TooFewSupportingIdeas",
                                        ),
                                    ),
                                ),
                                SummarisingIdea(
                                    statement="A group either sets ideas side by "
                                    "side or reasons from one to the next.",
                                    support=InductiveGrouping(
                                        question="What kinds are there?",
                                        kind="kinds of group",
                                        order=InductiveOrder.STRUCTURE,
                                        ideas=(
                                            EvidencedIdea(
                                                statement="An inductive group sets "
                                                "ideas of one kind side by side, "
                                                "ordered by time, structure or "
                                                "degree.",
                                            ),
                                            EvidencedIdea(
                                                statement="A deductive group is a "
                                                "chain whose last idea follows from "
                                                "the ones before.",
                                            ),
                                        ),
                                    ),
                                ),
                            ),
                        ),
                    ),
                ),
            ),
        ),
    )


def deck() -> Deck:
    """
    :return: A title slide, then the pyramid told as slides.
    """
    title = TitleSlide(
        course="Writing clear messages",
        title="The Minto Pyramid",
        people=[Person(name="Your Name")],
        place="Bremen, Germany",
        date="1st of January 2027",
        image=Asset.ROBOT_SKETCH,
    )
    look = PyramidDeckLook(theme=THEME)
    return look.deck(
        pyramid=pyramid(),
        title="The Minto Pyramid",
        author="Your Name",
        opening=[title],
    )


if __name__ == "__main__":
    made = deck()
    PowerPointRenderer(deck=made, path=Path(__file__).with_suffix(".pptx")).render()
    PDFRenderer(deck=made, path=Path(__file__).with_suffix(".pdf")).render()
