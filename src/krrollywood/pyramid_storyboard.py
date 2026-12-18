"""
A pyramid told from the top down: the introduction, the answer with its key line, every
grouping under it with its evidence, and a recap. What is said follows from the pyramid
alone; a :class:`PyramidPresentation` draws each part, such as a :class:`PyramidLook` a
narrated storyboard's scenes, or a deck look a lecture deck's slides.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import timedelta

from typing_extensions import TYPE_CHECKING

from krrollywood.narration import NarratedLine, NarratedScene, Storyboard
from krrollywood.pyramid import (
    DeductiveGrouping,
    EvidencedIdea,
    IdeaGrouping,
    MintoPyramid,
    PyramidEvidence,
    PyramidExhibit,
    PyramidIdea,
    PyramidIntroduction,
    SummarisingIdea,
)
from krrollywood.video import Video

if TYPE_CHECKING:
    from krrollywood.pyramid_map import PyramidMap

# %% the words a look writes of its own


@dataclass(frozen=True, kw_only=True)
class PyramidWording:
    """
    The words a look writes beside the author's own, such as the labels of the
    introduction; a video in another language gives its own.
    """

    introduction: str = "Introduction"
    """
    What the introduction is headed, where a look heads it.
    """

    answer: str = "Answer"
    """
    What the part of the answer is called, where a look names it, such as a deck's
    section.
    """

    situation: str = "Situation"
    """
    The label of the situation.
    """

    complication: str = "Complication"
    """
    The label of the complication.
    """

    question: str = "Question"
    """
    The label of the question the introduction raises.
    """

    evidence: str = "Evidence"
    """
    What a scene of an idea's evidence is headed.
    """

    fact: str = "Fact"
    """
    The label of a piece of evidence that names no source.
    """

    recap: str = "In short"
    """
    What the recap is headed.
    """

    conclusion: str = "So"
    """
    The label of the conclusion of a deductive grouping.
    """

    def idea_labels(self, *, grouping: IdeaGrouping) -> tuple[str, ...]:
        """
        :param grouping: A grouping of ideas.
        :return: One label per idea: its number, and for the conclusion of a deduction
            the conclusion's label instead.
        """
        labels = [str(number) for number in range(1, len(grouping.ideas) + 1)]
        if isinstance(grouping, DeductiveGrouping):
            labels[-1] = self.conclusion
        return tuple(labels)

    def evidence_label(self, *, evidence: PyramidEvidence) -> str:
        """
        :param evidence: A piece of evidence.
        :return: Its source, or the label of a fact where it names none.
        """
        return evidence.source if evidence.source is not None else self.fact


# %% what draws the parts


type PyramidStone = PyramidIdea | PyramidEvidence
"""
One stone of the pyramid's structure: an idea, or a piece of evidence under one.
"""


@dataclass(frozen=True, kw_only=True)
class PyramidFocus:
    """
    Where in the pyramid a part stands: what it is about and every stone it says,
    each the very object of the pyramid it stands for.
    """

    subject: PyramidStone | None = None
    """
    What the part is about: the point of a grouping, an idea with its evidence or an
    exhibit; none for the introduction, which comes before the pyramid.
    """

    said: tuple[PyramidStone, ...] = ()
    """
    Every stone the part says, its subject among them.
    """

    def says(self, *, stone: PyramidStone) -> bool:
        """
        :param stone: A stone of the pyramid.
        :return: Whether the part says that very stone, not one equal to it.
        """
        return any(said is stone for said in self.said)


@dataclass(frozen=True, kw_only=True)
class PresentedPart[Part]:
    """
    One part of a pyramid as a presentation draws it, with the lines said over it and
    where in the pyramid it stands.
    """

    drawn: Part
    """
    What the presentation drew, such as a video's scene or a deck's slide.
    """

    lines: tuple[NarratedLine, ...]
    """
    What is said over it, in turn.
    """

    focus: PyramidFocus
    """
    Where in the pyramid it stands.
    """


@dataclass(kw_only=True)
class PyramidPresentation[Part](ABC):
    """
    How a pyramid's parts are drawn, such as a video's scenes or a deck's slides, told
    from the top down: the introduction, the governing thought with its key line, every
    idea under it in reading order, and a recap. Each part is given the lines said over
    it, one per idea or fact.
    """

    wording: PyramidWording = field(default_factory=PyramidWording)
    """
    The words the presentation writes of its own.
    """

    @abstractmethod
    def introduction(
        self, *, introduction: PyramidIntroduction, lines: tuple[NarratedLine, ...]
    ) -> Part:
        """
        :param introduction: What leads the audience to the question.
        :param lines: The situation, the complication and the question, said in turn.
        :return: The part they are said over.
        """

    @abstractmethod
    def grouping(self, *, idea: SummarisingIdea, lines: tuple[NarratedLine, ...]) -> Part:
        """
        :param idea: The idea that sums up a grouping.
        :param lines: The idea, then each idea of its grouping, said in turn.
        :return: The part they are said over.
        """

    @abstractmethod
    def evidenced_idea(
        self,
        *,
        idea: EvidencedIdea,
        facts: tuple[PyramidEvidence, ...],
        lines: tuple[NarratedLine, ...],
    ) -> Part:
        """
        :param idea: An idea at the bottom of the pyramid.
        :param facts: Its evidence that is stated rather than shown as an exhibit.
        :param lines: The idea, then each of those facts, said in turn.
        :return: The part they are said over.
        """

    @abstractmethod
    def exhibit(
        self, *, exhibit: PyramidExhibit, lines: tuple[NarratedLine, ...]
    ) -> Part:
        """
        :param exhibit: Evidence shown as a video of the author's own.
        :param lines: Its fact.
        :return: The part it is said over.
        """

    @abstractmethod
    def recap(self, *, pyramid: MintoPyramid, lines: tuple[NarratedLine, ...]) -> Part:
        """
        :param pyramid: The whole message.
        :param lines: Each idea of the key line, then the governing thought, said in
            turn.
        :return: The part they are said over.
        """

    def parts(self, *, pyramid: MintoPyramid) -> list[PresentedPart[Part]]:
        """
        :param pyramid: The message told.
        :return: The introduction; the governing thought with its key line; every idea
            under it in reading order; and the recap, each with its lines.
        """
        introduction = pyramid.introduction
        opening = tuple(
            NarratedLine(written=text)
            for text in (
                introduction.situation,
                introduction.complication,
                introduction.question,
            )
        )
        parts = [
            PresentedPart(
                drawn=self.introduction(introduction=introduction, lines=opening),
                lines=opening,
                focus=PyramidFocus(),
            ),
            self._grouping_part(idea=pyramid.governing_thought),
        ]
        for idea in pyramid.key_line.ideas:
            parts.extend(self._parts_under(idea=idea))
        closing = tuple(
            NarratedLine(written=idea.statement)
            for idea in (*pyramid.key_line.ideas, pyramid.governing_thought)
        )
        parts.append(
            PresentedPart(
                drawn=self.recap(pyramid=pyramid, lines=closing),
                lines=closing,
                focus=PyramidFocus(
                    subject=pyramid.governing_thought,
                    said=(pyramid.governing_thought, *pyramid.key_line.ideas),
                ),
            )
        )
        return parts

    def _parts_under(self, *, idea: PyramidIdea) -> list[PresentedPart[Part]]:
        """
        :param idea: An idea of a grouping.
        :return: The parts that tell it: a summarising idea's grouping and the parts of
            every idea in it; an evidenced idea's evidence, if it has any.
        """
        if isinstance(idea, SummarisingIdea):
            parts = [self._grouping_part(idea=idea)]
            for below in idea.support.ideas:
                parts.extend(self._parts_under(idea=below))
            return parts
        if not isinstance(idea, EvidencedIdea) or not idea.evidence:
            return []
        return self._evidence_parts(idea=idea)

    def _grouping_part(self, *, idea: SummarisingIdea) -> PresentedPart[Part]:
        """
        :param idea: An idea that sums up a grouping.
        :return: The part saying the idea, then each idea of its grouping.
        """
        lines = tuple(
            NarratedLine(written=each.statement) for each in (idea, *idea.support.ideas)
        )
        return PresentedPart(
            drawn=self.grouping(idea=idea, lines=lines),
            lines=lines,
            focus=PyramidFocus(subject=idea, said=(idea, *idea.support.ideas)),
        )

    def _evidence_parts(self, *, idea: EvidencedIdea) -> list[PresentedPart[Part]]:
        """
        :param idea: An idea with evidence.
        :return: The part saying the idea and its stated facts, then one part per
            exhibit, its fact said over it.
        """
        facts = tuple(
            evidence
            for evidence in idea.evidence
            if not isinstance(evidence, PyramidExhibit)
        )
        lines = (NarratedLine(written=idea.statement),) + tuple(
            NarratedLine(written=fact.fact) for fact in facts
        )
        parts = [
            PresentedPart(
                drawn=self.evidenced_idea(idea=idea, facts=facts, lines=lines),
                lines=lines,
                focus=PyramidFocus(subject=idea, said=(idea, *facts)),
            )
        ]
        for evidence in idea.evidence:
            if isinstance(evidence, PyramidExhibit):
                said = (NarratedLine(written=evidence.fact),)
                parts.append(
                    PresentedPart(
                        drawn=self.exhibit(exhibit=evidence, lines=said),
                        lines=said,
                        focus=PyramidFocus(subject=evidence, said=(evidence,)),
                    )
                )
        return parts


# %% what draws the scenes


@dataclass(kw_only=True)
class PyramidLook(PyramidPresentation[Video], ABC):
    """
    How a pyramid's scenes are drawn. Each scene is given the lines said over it and
    plays one beat per line, in the order the lines are given.
    """

    pause: timedelta = timedelta(seconds=0.5)
    """
    How long it is between two lines of one scene: the storyboard's pause, which an
    animated scene paces its beats by.
    """

    pyramid_map: PyramidMap | None = None
    """
    The map of the pyramid drawn in a corner of every scene, exhibits included, to show
    where in the argument the video stands; none for no map. The look's own scenes
    keep clear of it; an author's exhibit should leave its corner free.
    """

    def exhibit(
        self, *, exhibit: PyramidExhibit, lines: tuple[NarratedLine, ...]
    ) -> Video:
        """
        :return: The video its author made, played as it is.
        """
        return exhibit.exhibit


# %% the scenes in order


@dataclass(kw_only=True)
class PyramidNarrative:
    """
    A pyramid told from the top down, in the look its author picked.
    """

    pyramid: MintoPyramid
    """
    The message told.
    """

    look: PyramidLook
    """
    How its scenes are drawn.
    """

    def storyboard(self) -> Storyboard:
        """
        :return: The scenes in order, each with the lines said over it, paused as the
            look paces them.
        """
        return Storyboard(scenes=self.scenes(), pause=self.look.pause)

    def scenes(self) -> list[NarratedScene]:
        """
        :return: The introduction; the governing thought with its key line; every idea
            under it in reading order; and the recap.
        """
        parts = self.look.parts(pyramid=self.pyramid)
        if self.look.pyramid_map is None:
            drawn = [part.drawn for part in parts]
        else:
            drawn = self.look.pyramid_map.scenes_over(pyramid=self.pyramid, parts=parts)
        return [
            NarratedScene(role_taker=scene, lines=part.lines)
            for scene, part in zip(drawn, parts)
        ]
