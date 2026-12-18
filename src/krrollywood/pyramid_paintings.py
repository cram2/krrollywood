"""
A pyramid drawn as animated Manim scenes: a point written on, then a card per idea or
fact revealed with the line that says it.
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass, field
from datetime import timedelta

from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    FadeIn,
    Mobject,
    ReplacementTransform,
    VGroup,
    config,
)

from krrollywood.animation import AnimatedScene
from krrollywood.cache import SceneCache
from krrollywood.frame import Resolution
from krrollywood.manim_drawing import (
    ManimAnimationStep,
    ManimCard,
    ManimHeadline,
    ManimLetterWeight,
    ManimRenderer,
    ManimRenderQuality,
    ManimScenePainter,
    ManimScenePainting,
)
from krrollywood.manim_paintings import CardText
from krrollywood.narration import NarratedLine
from krrollywood.pyramid import (
    EvidencedIdea,
    MintoPyramid,
    PyramidEvidence,
    PyramidIntroduction,
    SummarisingIdea,
)
from krrollywood.pyramid_storyboard import PyramidLook
from krrollywood.speech import TextToSpeech
from krrollywood.theme import PredefinedVideoTheme, VideoTheme

# %% a point and its cards


@dataclass(kw_only=True)
class ManimPyramidCards(ManimScenePainting):
    """
    A point written on, then one card revealed per beat, and a closing line that
    replaces them on the last beat: a beat for the point, each card and the closing
    line, in that order, for those it has.
    """

    heading: str | None
    """
    What the scene is, written small in the top left corner; none for nothing.
    """

    cards: tuple[CardText, ...]
    """
    The cards, revealed from left to right.
    """

    point: str | None = None
    """
    The point the cards are under, written on the first beat; none for cards alone.
    """

    closing: str | None = None
    """
    The line that replaces the point and the cards on the last beat; none to keep them.
    """

    letters_per_row: int = 22
    """
    How many letters a row of a card holds before it breaks.
    """

    card_width: float = 3.9
    """
    How wide one card is, in Manim's units.
    """

    letters_per_point_row: int = 44
    """
    How many letters a row of the point holds before it breaks.
    """

    widest: float = 12.6
    """
    How wide the point and the cards may be together, in Manim's units.
    """

    tallest: float = 5.4
    """
    How tall the point and the cards may be together, in Manim's units.
    """

    middle: float = 0.56
    """
    How far above the frame's centre they are centred, in Manim's units: the middle of
    the room above the subtitles.
    """

    highest: float | None = None
    """
    How far above the frame's centre they may reach at most, in Manim's units, such as
    to keep a pyramid's map clear; none for as high as :attr:`tallest` lets them. They
    are then centred in the room left between there and the bottom of
    :attr:`tallest`.
    """

    @property
    def lowest(self) -> float:
        """
        How far above the frame's centre the point and the cards reach down to at
        most, in Manim's units: the bottom of the room above the subtitles.
        """
        return self.middle - self.tallest / 2

    @property
    def room(self) -> float:
        """
        How tall the point and the cards may be together, in Manim's units.
        """
        if self.highest is None:
            return self.tallest
        return min(self.tallest, self.highest - self.lowest)

    @property
    def centre(self) -> float:
        """
        How far above the frame's centre the point and the cards are centred, in
        Manim's units.
        """
        return self.lowest + self.room / 2

    def beats(
        self, *, painter: ManimScenePainter, theme: VideoTheme
    ) -> list[tuple[ManimAnimationStep, ...]]:
        if self.heading is not None:
            painter.add(
                ManimHeadline(
                    words=self.heading, size=20.0, color=theme.muted, theme=theme
                )
                .built()
                .to_corner(UP + LEFT, buff=0.38)
            )
        shown = VGroup()
        point = None
        if self.point is not None:
            point = self.rows(
                text=self.point,
                letters=self.letters_per_point_row,
                size=36.0,
                weight=ManimLetterWeight.BOLD,
                theme=theme,
            )
            shown.add(point)
        cards = self.built_cards(theme=theme)
        if cards:
            shown.add(cards)
        shown.arrange(DOWN, buff=0.55)
        self.fitted(shown=shown)
        beats: list[tuple[ManimAnimationStep, ...]] = []
        if point is not None:
            beats.append(
                (
                    ManimAnimationStep(
                        length=timedelta(seconds=0.9),
                        drawn=(FadeIn(point, shift=UP * 0.2),),
                    ),
                )
            )
        beats.extend(
            (ManimAnimationStep(drawn=(FadeIn(card, shift=UP * 0.25),)),)
            for card in cards
        )
        if self.closing is not None:
            closing = self.rows(
                text=self.closing,
                letters=self.letters_per_point_row,
                size=40.0,
                weight=ManimLetterWeight.BOLD,
                theme=theme,
            )
            self.fitted(shown=closing)
            beats.append(
                (ManimAnimationStep(drawn=(ReplacementTransform(shown, closing),)),)
            )
        return beats

    def fitted(self, *, shown: Mobject) -> None:
        """
        Make what is shown smaller where it is wider than :attr:`widest` or taller than
        the :attr:`room`, and centre it in the room.

        :param shown: What is shown.
        """
        if shown.width > self.widest:
            shown.scale_to_fit_width(self.widest)
        if shown.height > self.room:
            shown.scale_to_fit_height(self.room)
        shown.move_to(UP * self.centre)

    def built_cards(self, *, theme: VideoTheme) -> VGroup:
        """
        :param theme: The colours and fonts to draw in.
        :return: The cards side by side, three to a row, all as tall as the tallest
            needs.
        """
        bodies = [
            tuple(
                row
                for line in card.body
                for row in textwrap.wrap(line, width=self.letters_per_row)
            )
            for card in self.cards
        ]
        most_rows = max((len(body) for body in bodies), default=0)
        built = VGroup(
            *[
                ManimCard(
                    heading=card.heading,
                    body=body,
                    color=theme.accent,
                    theme=theme,
                    width=self.card_width,
                    height=1.0 + 0.34 * most_rows,
                ).built()
                for card, body in zip(self.cards, bodies)
            ]
        )
        if len(built) > 3:
            return built.arrange_in_grid(cols=3, buff=0.35)
        return built.arrange(RIGHT, buff=0.35)

    @staticmethod
    def rows(
        *,
        text: str,
        letters: int,
        size: float,
        weight: ManimLetterWeight,
        theme: VideoTheme,
    ) -> Mobject:
        """
        :param text: What to write.
        :param letters: How many letters a row holds before it breaks.
        :param size: The height of the letters.
        :param weight: How heavy they are.
        :param theme: The colours and fonts to draw in.
        :return: The text, broken into centred rows.
        """
        return VGroup(
            *[
                ManimHeadline(words=row, size=size, weight=weight, theme=theme).built()
                for row in textwrap.wrap(text, width=letters)
            ]
        ).arrange(DOWN, buff=0.16)


# %% the look


@dataclass(kw_only=True)
class ManimPyramidLook(PyramidLook):
    """
    A pyramid drawn as animated scenes, each revealing what its lines say as they are
    said.
    """

    voice: TextToSpeech
    """
    What says the lines, measured to pace the beats: the production's own voice.
    """

    theme: VideoTheme = PredefinedVideoTheme.NEUTRAL
    """
    The colours and fonts the scenes are drawn in.
    """

    cache: SceneCache | None = None
    """
    Where the drawn frames are kept; they are drawn afresh every time where none is
    given.
    """

    quality: ManimRenderQuality = ManimRenderQuality.HIGH
    """
    How finely Manim draws.
    """

    resolution: Resolution = field(default_factory=Resolution.standard)
    """
    The size every frame has.
    """

    frames_per_second: int = 25
    """
    The rate the scenes are drawn at: the timeline's.
    """

    held_after: timedelta = timedelta(seconds=0.8)
    """
    How long each scene holds its last frame after its beats: at least the storyboard's
    lead and the timeline's dissolve together, so a scene's last line ends before the
    next scene's first begins.
    """

    @property
    def highest(self) -> float | None:
        """
        How far above the frame's centre a scene's point and cards may reach, in
        Manim's units: below the pyramid's map where the look has one, else as high
        as they fit.
        """
        if self.pyramid_map is None:
            return None
        units_per_pixel = config.frame_height / self.resolution.height
        return (self.resolution.height / 2 - self.pyramid_map.clear_below) * (
            units_per_pixel
        )

    def introduction(
        self, *, introduction: PyramidIntroduction, lines: tuple[NarratedLine, ...]
    ) -> AnimatedScene:
        return self.scene(
            painting=ManimPyramidCards(
                highest=self.highest,
                heading=None,
                cards=(
                    CardText(
                        heading=self.wording.situation, body=(introduction.situation,)
                    ),
                    CardText(
                        heading=self.wording.complication,
                        body=(introduction.complication,),
                    ),
                    CardText(
                        heading=self.wording.question, body=(introduction.question,)
                    ),
                ),
            ),
            lines=lines,
        )

    def grouping(
        self, *, idea: SummarisingIdea, lines: tuple[NarratedLine, ...]
    ) -> AnimatedScene:
        return self.scene(
            painting=ManimPyramidCards(
                highest=self.highest,
                heading=idea.support.question,
                point=idea.statement,
                cards=tuple(
                    CardText(heading=label, body=(below.statement,))
                    for label, below in zip(
                        self.wording.idea_labels(grouping=idea.support),
                        idea.support.ideas,
                    )
                ),
            ),
            lines=lines,
        )

    def evidenced_idea(
        self,
        *,
        idea: EvidencedIdea,
        facts: tuple[PyramidEvidence, ...],
        lines: tuple[NarratedLine, ...],
    ) -> AnimatedScene:
        return self.scene(
            painting=ManimPyramidCards(
                highest=self.highest,
                heading=self.wording.evidence,
                point=idea.statement,
                cards=tuple(
                    CardText(
                        heading=self.wording.evidence_label(evidence=fact),
                        body=(fact.fact,),
                    )
                    for fact in facts
                ),
            ),
            lines=lines,
        )

    def recap(
        self, *, pyramid: MintoPyramid, lines: tuple[NarratedLine, ...]
    ) -> AnimatedScene:
        return self.scene(
            painting=ManimPyramidCards(
                highest=self.highest,
                heading=self.wording.recap,
                cards=tuple(
                    CardText(heading=label, body=(idea.statement,))
                    for label, idea in zip(
                        self.wording.idea_labels(grouping=pyramid.key_line),
                        pyramid.key_line.ideas,
                    )
                ),
                closing=pyramid.governing_thought.statement,
            ),
            lines=lines,
        )

    def scene(
        self, *, painting: ManimScenePainting, lines: tuple[NarratedLine, ...]
    ) -> AnimatedScene:
        """
        :param painting: What the scene draws.
        :param lines: The lines said over it, one beat each.
        :return: The scene, drawn in this look's theme, size and rate.
        """
        return AnimatedScene(
            renderer=ManimRenderer(
                painting=painting,
                theme=self.theme,
                cache=self.cache,
                quality=self.quality,
            ),
            lines=lines,
            voice=self.voice,
            pause=self.pause,
            resolution=self.resolution,
            frames_per_second=self.frames_per_second,
            held_after=self.held_after,
        )
