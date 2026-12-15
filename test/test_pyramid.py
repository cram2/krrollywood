"""
Tests for :mod:`krrollywood.pyramid`: a message built as Minto's pyramid, and the rules
the principle sets on it.
"""

from __future__ import annotations

import pytest

from krrollywood.exceptions import IdeaInTwoPlaces, TooFewSupportingIdeas
from krrollywood.pyramid import (
    DeductiveGrouping,
    PyramidEvidence,
    InductiveOrder,
    InductiveGrouping,
    PyramidIntroduction,
    EvidencedIdea,
    SummarisingIdea,
    MintoPyramid,
)

SPILLS = EvidencedIdea(
    statement="The robot spilled in one pour of twelve.",
    evidence=(PyramidEvidence(fact="11 of 12 pours without spilling", source="run 7"),),
)
SLOWER = EvidencedIdea(statement="It pours a third slower than a person.")
HOLDS_CUPS = EvidencedIdea(statement="It holds every cup of the kitchen.")


def reasons_to_deploy() -> InductiveGrouping:
    """
    :return: Three reasons of one kind, from the most important down.
    """
    return InductiveGrouping(
        question="Why is it ready?",
        kind="reasons",
        order=InductiveOrder.DEGREE,
        ideas=(SPILLS, SLOWER, HOLDS_CUPS),
    )


def pouring_pyramid() -> MintoPyramid:
    """
    :return: A pyramid two levels deep, whose key line holds a deduction.
    """
    ready = SummarisingIdea(
        statement="Pouring is ready for the kitchen.", support=reasons_to_deploy()
    )
    return MintoPyramid(
        introduction=PyramidIntroduction(
            situation="The robot pours drinks in simulation.",
            complication="The kitchen wants it to pour for guests next month.",
            question="Should it pour for guests?",
        ),
        governing_thought=SummarisingIdea(
            statement="Let it pour for guests next month.",
            support=DeductiveGrouping(
                question="Why let it?",
                ideas=(
                    EvidencedIdea(statement="Guests are served what is ready."),
                    ready,
                    EvidencedIdea(statement="So guests can be served by the robot."),
                ),
            ),
        ),
    )


def test_the_key_line_is_the_group_under_the_governing_thought() -> None:
    """
    The key line answers the question the governing thought raises.
    """
    pyramid = pouring_pyramid()
    assert pyramid.key_line is pyramid.governing_thought.support
    assert pyramid.key_line.question == "Why let it?"


def test_a_deduction_concludes_with_its_last_idea() -> None:
    """
    A deductive chain's last idea is its conclusion; the ones before are its premises.
    """
    chain = pouring_pyramid().key_line
    assert isinstance(chain, DeductiveGrouping)
    assert chain.conclusion.statement == "So guests can be served by the robot."
    assert [premise.statement for premise in chain.premises] == [
        "Guests are served what is ready.",
        "Pouring is ready for the kitchen.",
    ]


def test_an_induction_names_its_kind_and_its_order() -> None:
    """
    An inductive group keeps the plural noun its ideas fall under and their order.
    """
    group = reasons_to_deploy()
    assert group.kind == "reasons"
    assert group.order is InductiveOrder.DEGREE
    assert group.ideas == (SPILLS, SLOWER, HOLDS_CUPS)


def test_evidenced_ideas_carry_the_evidence_a_scene_can_show() -> None:
    """
    An evidenced idea keeps its evidence; one without any is a plain statement.
    """
    assert SPILLS.evidence[0].fact == "11 of 12 pours without spilling"
    assert SPILLS.evidence[0].source == "run 7"
    assert SLOWER.evidence == ()


def test_ideas_are_read_from_the_top_down_and_left_to_right() -> None:
    """
    The reading order visits each point before the group under it, and a group's
    ideas in their own order.
    """
    statements = [idea.statement for idea in pouring_pyramid().reading_order]
    assert statements == [
        "Let it pour for guests next month.",
        "Guests are served what is ready.",
        "Pouring is ready for the kitchen.",
        SPILLS.statement,
        SLOWER.statement,
        HOLDS_CUPS.statement,
        "So guests can be served by the robot.",
    ]


def test_the_evidenced_ideas_are_the_ideas_without_a_grouping_under_them() -> None:
    """
    The evidenced ideas are the ones at the bottom of the pyramid, in reading order.
    """
    bottom = pouring_pyramid().evidenced_ideas
    assert all(isinstance(idea, EvidencedIdea) for idea in bottom)
    assert SPILLS in bottom and len(bottom) == 5


@pytest.mark.parametrize("ideas", [(), (SLOWER,)])
@pytest.mark.parametrize(
    "grouping_type, extra",
    [
        (DeductiveGrouping, {}),
        (InductiveGrouping, {"kind": "reasons", "order": InductiveOrder.TIME}),
    ],
)
def test_a_group_of_fewer_than_two_ideas_is_refused(
    grouping_type: type, extra: dict, ideas: tuple[EvidencedIdea, ...]
) -> None:
    """
    No idea, or one alone, groups nothing, whichever way it would be argued.
    """
    with pytest.raises(TooFewSupportingIdeas):
        grouping_type(question="Why?", ideas=ideas, **extra)


def test_an_idea_in_two_places_of_one_pyramid_is_refused() -> None:
    """
    Each idea has one place in the pyramid.
    """
    with pytest.raises(IdeaInTwoPlaces):
        MintoPyramid(
            introduction=PyramidIntroduction(
                situation="S.", complication="C.", question="Q?"
            ),
            governing_thought=SummarisingIdea(
                statement="A.",
                support=InductiveGrouping(
                    question="Why?",
                    kind="reasons",
                    order=InductiveOrder.STRUCTURE,
                    ideas=(
                        SLOWER,
                        SummarisingIdea(
                            statement="B.",
                            support=DeductiveGrouping(
                                question="How so?", ideas=(SLOWER, HOLDS_CUPS)
                            ),
                        ),
                    ),
                ),
            ),
        )
