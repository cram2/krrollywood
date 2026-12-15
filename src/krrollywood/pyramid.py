"""
A message built as Minto's pyramid: an introduction that leads to a question, the answer
to it on top, and under every point the group of ideas that answers the question it
raises. The rules the principle sets raise exceptions; whether a group leaves nothing out
and says nothing twice (MECE) stays the author's judgment.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum, auto

from krrollywood.exceptions import IdeaInTwoPlaces, TooFewSupportingIdeas

# %% ideas


@dataclass(frozen=True, kw_only=True)
class Evidence:
    """
    Something a scene can show to bear out an idea at the bottom of the pyramid. Kinds a
    scene shows differently, such as a table or a figure, are subclasses.
    """

    fact: str
    """
    What it shows, as a sentence.
    """

    source: str | None = None
    """
    Where it comes from, such as an experiment or a paper; ``None`` when it is not
    given.
    """


@dataclass(frozen=True, kw_only=True)
class Idea(ABC):
    """
    One statement of the pyramid.
    """

    statement: str
    """
    The idea, as a sentence that says something.
    """

    @property
    @abstractmethod
    def reading_order(self) -> tuple[Idea, ...]:
        """
        This idea, then every idea under it, from the top down and left to right.
        """


@dataclass(frozen=True, kw_only=True)
class Leaf(Idea):
    """
    An idea at the bottom of the pyramid, borne out by evidence rather than by ideas.
    """

    evidence: tuple[Evidence, ...] = ()
    """
    What bears it out; none for a statement that needs no showing.
    """

    @property
    def reading_order(self) -> tuple[Idea, ...]:
        """
        The leaf alone.
        """
        return (self,)


@dataclass(frozen=True, kw_only=True)
class Point(Idea):
    """
    An idea that sums up the group of ideas under it.
    """

    support: SupportingGroup
    """
    The ideas it sums up, which answer the question it raises.
    """

    @property
    def reading_order(self) -> tuple[Idea, ...]:
        """
        The point, then each idea of its group with the ideas under that.
        """
        return (self,) + tuple(
            below for idea in self.support.ideas for below in idea.reading_order
        )


# %% groups of ideas


class IdeaOrder(Enum):
    """
    The order the ideas of an inductive group are put in.
    """

    TIME = auto()
    """
    As one happens after another, such as the steps of a process.
    """

    STRUCTURE = auto()
    """
    As the parts of a whole are laid out, such as the rooms of a house.
    """

    DEGREE = auto()
    """
    From the one that has the most of what they share to the one that has the least,
    such as the most important reason first.
    """


@dataclass(frozen=True, kw_only=True)
class SupportingGroup(ABC):
    """
    The ideas under a point, which answer the question it raises.
    """

    question: str
    """
    The question the point above raises, such as "Why?" or "How?".
    """

    ideas: tuple[Idea, ...]
    """
    The ideas, at least two, in the order they are read.
    """

    def __post_init__(self) -> None:
        """
        Refuses a group of fewer than two ideas.
        """
        if len(self.ideas) < 2:
            raise TooFewSupportingIdeas(question=self.question, ideas=self.ideas)


@dataclass(frozen=True, kw_only=True)
class DeductiveGroup(SupportingGroup):
    """
    A chain of reasoning whose last idea follows from the ones before it; the point
    above sums it up, resting on that conclusion.
    """

    @property
    def premises(self) -> tuple[Idea, ...]:
        """
        The ideas the conclusion follows from.
        """
        return self.ideas[:-1]

    @property
    def conclusion(self) -> Idea:
        """
        The idea that follows from the premises.
        """
        return self.ideas[-1]


@dataclass(frozen=True, kw_only=True)
class InductiveGroup(SupportingGroup):
    """
    Ideas of one kind side by side, which the point above says what they have in common.
    """

    kind: str
    """
    The plural noun each of the ideas is one of, such as "reasons" or "steps".
    """

    order: IdeaOrder
    """
    The order the ideas are put in.
    """


# %% the whole pyramid


@dataclass(frozen=True, kw_only=True)
class Introduction:
    """
    What the audience is told before the answer: what they know, what changed, and the
    question that raises.
    """

    situation: str
    """
    What the audience already knows and agrees with.
    """

    complication: str
    """
    What happened in that situation that raises a question.
    """

    question: str
    """
    The question the complication raises, which the governing thought answers.
    """


@dataclass(frozen=True, kw_only=True)
class Pyramid:
    """
    A whole message: the introduction, and the governing thought that answers its
    question with every idea under it.
    """

    introduction: Introduction
    """
    What leads the audience to the question.
    """

    governing_thought: Point
    """
    The answer to the introduction's question, at the top of the pyramid.
    """

    def __post_init__(self) -> None:
        """
        Refuses an idea that stands in two places.
        """
        placed: list[Idea] = []
        for idea in self.reading_order:
            if idea in placed:
                raise IdeaInTwoPlaces(idea=idea)
            placed.append(idea)

    @property
    def key_line(self) -> SupportingGroup:
        """
        The group under the governing thought, which answers the question it raises.
        """
        return self.governing_thought.support

    @property
    def reading_order(self) -> tuple[Idea, ...]:
        """
        Every idea, from the top down and left to right: each point before the ideas
        under it.
        """
        return self.governing_thought.reading_order

    @property
    def leaves(self) -> tuple[Leaf, ...]:
        """
        The ideas at the bottom of the pyramid, in reading order.
        """
        return tuple(idea for idea in self.reading_order if isinstance(idea, Leaf))
