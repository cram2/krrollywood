"""
A pyramid told as a narrated storyboard, from the top down: the introduction, the
answer with its key line, every grouping under it with its evidence, and a recap. What
is said follows from the pyramid alone; how each scene looks is the
:class:`PyramidLook` the video's author picks.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import timedelta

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

# %% the words a look writes of its own


@dataclass(frozen=True, kw_only=True)
class PyramidWording:
    """
    The words a look writes beside the author's own, such as the labels of the
    introduction; a video in another language gives its own.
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


# %% what draws the scenes


@dataclass(kw_only=True)
class PyramidLook(ABC):
    """
    How a pyramid's scenes are drawn. Each scene is given the lines said over it and
    plays one beat per line, in the order the lines are given.
    """

    pause: timedelta = timedelta(seconds=0.5)
    """
    How long it is between two lines of one scene: the storyboard's pause, which an
    animated scene paces its beats by.
    """

    wording: PyramidWording = field(default_factory=PyramidWording)
    """
    The words the look writes of its own.
    """

    @abstractmethod
    def introduction(
        self, *, introduction: PyramidIntroduction, lines: tuple[NarratedLine, ...]
    ) -> Video:
        """
        :param introduction: What leads the audience to the question.
        :param lines: The situation, the complication and the question, said in turn.
        :return: The scene they are said over.
        """

    @abstractmethod
    def grouping(
        self, *, idea: SummarisingIdea, lines: tuple[NarratedLine, ...]
    ) -> Video:
        """
        :param idea: The idea that sums up a grouping.
        :param lines: The idea, then each idea of its grouping, said in turn.
        :return: The scene they are said over.
        """

    @abstractmethod
    def evidenced_idea(
        self,
        *,
        idea: EvidencedIdea,
        facts: tuple[PyramidEvidence, ...],
        lines: tuple[NarratedLine, ...],
    ) -> Video:
        """
        :param idea: An idea at the bottom of the pyramid.
        :param facts: Its evidence that is stated rather than shown as an exhibit.
        :param lines: The idea, then each of those facts, said in turn.
        :return: The scene they are said over.
        """

    @abstractmethod
    def recap(self, *, pyramid: MintoPyramid, lines: tuple[NarratedLine, ...]) -> Video:
        """
        :param pyramid: The whole message.
        :param lines: Each idea of the key line, then the governing thought, said in
            turn.
        :return: The scene they are said over.
        """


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
        introduction = self.pyramid.introduction
        opening = tuple(
            NarratedLine(written=text)
            for text in (
                introduction.situation,
                introduction.complication,
                introduction.question,
            )
        )
        scenes = [
            NarratedScene(
                role_taker=self.look.introduction(
                    introduction=introduction, lines=opening
                ),
                lines=opening,
            ),
            self._grouping_scene(idea=self.pyramid.governing_thought),
        ]
        for idea in self.pyramid.key_line.ideas:
            scenes.extend(self._scenes_under(idea=idea))
        closing = tuple(
            NarratedLine(written=idea.statement)
            for idea in (*self.pyramid.key_line.ideas, self.pyramid.governing_thought)
        )
        scenes.append(
            NarratedScene(
                role_taker=self.look.recap(pyramid=self.pyramid, lines=closing),
                lines=closing,
            )
        )
        return scenes

    def _scenes_under(self, *, idea: PyramidIdea) -> list[NarratedScene]:
        """
        :param idea: An idea of a grouping.
        :return: The scenes that tell it: a summarising idea's grouping and the scenes
            of every idea in it; an evidenced idea's evidence, if it has any.
        """
        if isinstance(idea, SummarisingIdea):
            scenes = [self._grouping_scene(idea=idea)]
            for below in idea.support.ideas:
                scenes.extend(self._scenes_under(idea=below))
            return scenes
        if not isinstance(idea, EvidencedIdea) or not idea.evidence:
            return []
        return self._evidence_scenes(idea=idea)

    def _grouping_scene(self, *, idea: SummarisingIdea) -> NarratedScene:
        """
        :param idea: An idea that sums up a grouping.
        :return: The scene saying the idea, then each idea of its grouping.
        """
        lines = tuple(
            NarratedLine(written=each.statement) for each in (idea, *idea.support.ideas)
        )
        return NarratedScene(
            role_taker=self.look.grouping(idea=idea, lines=lines), lines=lines
        )

    def _evidence_scenes(self, *, idea: EvidencedIdea) -> list[NarratedScene]:
        """
        :param idea: An idea with evidence.
        :return: The scene saying the idea and its stated facts, then one scene per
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
        scenes = [
            NarratedScene(
                role_taker=self.look.evidenced_idea(
                    idea=idea, facts=facts, lines=lines
                ),
                lines=lines,
            )
        ]
        scenes.extend(
            NarratedScene(
                role_taker=evidence.exhibit,
                lines=(NarratedLine(written=evidence.fact),),
            )
            for evidence in idea.evidence
            if isinstance(evidence, PyramidExhibit)
        )
        return scenes
