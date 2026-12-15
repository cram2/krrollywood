"""
A video that tells why a robot may pour drinks for guests, built as Minto's pyramid.

Run it with ``python example_video.py`` to write ``example_video.mp4`` next to it. The
narrator is the Kokoro speech model (``pip install krrollywood[narrator]`` and its model
files, as krrollywood's README says).
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from krrollywood.production import VideoProduction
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
from krrollywood.pyramid_slides import PyramidSlideLook
from krrollywood.pyramid_storyboard import PyramidNarrative
from krrollywood.slides import TabularDataRow, TabularDataSlide
from krrollywood.speech import KokoroTextToSpeech, TextToSpeech
from krrollywood.theme import PredefinedVideoTheme

AUDIENCE = "The kitchen staff, who decide whether the robot serves guests."
"""
Who the video is for: what they know already and what they are to decide.
"""

THEME = PredefinedVideoTheme.NEUTRAL.value
"""
The colours and fonts every scene is drawn in.
"""

POUR_RESULTS = TabularDataSlide(
    title="Pours in simulation",
    rows=(
        TabularDataRow(row_name="Pours run", value="12"),
        TabularDataRow(row_name="Steepest tilt", value="28°"),
    ),
    held_for=timedelta(seconds=2),
    theme=THEME,
)
"""
The table of results shown while its fact is said.
"""


def pyramid() -> MintoPyramid:
    """
    :return: The message: the introduction, the answer on top and the ideas under it.
    """
    return MintoPyramid(
        introduction=PyramidIntroduction(
            situation="The robot pours drinks in simulation.",
            complication="The kitchen wants it to pour for guests.",
            question="Should it pour for guests?",
        ),
        governing_thought=SummarisingIdea(
            statement="Let the robot pour for guests.",
            support=InductiveGrouping(
                question="Why?",
                kind="reasons",
                order=InductiveOrder.DEGREE,
                ideas=(
                    SummarisingIdea(
                        statement="It does not spill, since it never tilts a cup too far.",
                        support=DeductiveGrouping(
                            question="Why can we be sure?",
                            ideas=(
                                EvidencedIdea(
                                    statement="A cup spills only when tilted past forty degrees.",
                                    evidence=(
                                        PyramidEvidence(
                                            fact="Cups tilted up to forty degrees kept every drop.",
                                            source="Tilt test",
                                        ),
                                    ),
                                ),
                                EvidencedIdea(
                                    statement="The robot never tilted a cup past thirty degrees.",
                                    evidence=(
                                        PyramidExhibit(
                                            fact="In twelve pours, the steepest tilt was twenty-eight degrees.",
                                            exhibit=POUR_RESULTS,
                                        ),
                                    ),
                                ),
                                EvidencedIdea(
                                    statement="It will not spill a guest's drink.",
                                ),
                            ),
                        ),
                    ),
                    EvidencedIdea(
                        statement="Guests wait no longer than for a person.",
                    ),
                ),
            ),
        ),
    )


def production(*, voice: TextToSpeech) -> VideoProduction:
    """
    :param voice: Who says the lines.
    :return: The pyramid told as still slides.
    """
    look = PyramidSlideLook(theme=THEME)
    storyboard = PyramidNarrative(pyramid=pyramid(), look=look).storyboard()
    return VideoProduction(storyboard=storyboard, voice=voice)


if __name__ == "__main__":
    production(voice=KokoroTextToSpeech()).written_to(
        path=Path(__file__).with_suffix(".mp4")
    )
