"""
Tests for :mod:`krrollywood.pyramid`: a message built as Minto's pyramid, and the rules
the principle sets on it.
"""

from __future__ import annotations

import pytest

from krrollywood.exceptions import IdeaInTwoPlaces, TooFewSupportingIdeas
from krrollywood.pyramid import (
    DeductiveGroup,
    Evidence,
    IdeaOrder,
    InductiveGroup,
    Introduction,
    Leaf,
    Point,
    Pyramid,
)

SPILLS = Leaf(
    statement="The robot spilled in one pour of twelve.",
    evidence=(Evidence(fact="11 of 12 pours without spilling", source="run 7"),),
)
SLOWER = Leaf(statement="It pours a third slower than a person.")
HOLDS_CUPS = Leaf(statement="It holds every cup of the kitchen.")


def reasons_to_deploy() -> InductiveGroup:
    """
    :return: Three reasons of one kind, from the most important down.
    """
    return InductiveGroup(
        question="Why is it ready?",
        kind="reasons",
        order=IdeaOrder.DEGREE,
        ideas=(SPILLS, SLOWER, HOLDS_CUPS),
    )


def pouring_pyramid() -> Pyramid:
    """
    :return: A pyramid two levels deep, whose key line holds a deduction.
    """
    ready = Point(
        statement="Pouring is ready for the kitchen.", support=reasons_to_deploy()
    )
    return Pyramid(
        introduction=Introduction(
            situation="The robot pours drinks in simulation.",
            complication="The kitchen wants it to pour for guests next month.",
            question="Should it pour for guests?",
        ),
        governing_thought=Point(
            statement="Let it pour for guests next month.",
            support=DeductiveGroup(
                question="Why let it?",
                ideas=(
                    Leaf(statement="Guests are served what is ready."),
                    ready,
                    Leaf(statement="So guests can be served by the robot."),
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
    assert isinstance(chain, DeductiveGroup)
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
    assert group.order is IdeaOrder.DEGREE
    assert group.ideas == (SPILLS, SLOWER, HOLDS_CUPS)


def test_leaves_carry_the_evidence_a_scene_can_show() -> None:
    """
    A leaf keeps its evidence; one without any is a plain statement.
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


def test_the_leaves_are_the_ideas_without_a_group_under_them() -> None:
    """
    The leaves are the ideas at the bottom of the pyramid, in reading order.
    """
    leaves = pouring_pyramid().leaves
    assert all(isinstance(leaf, Leaf) for leaf in leaves)
    assert SPILLS in leaves and len(leaves) == 5


@pytest.mark.parametrize("ideas", [(), (SLOWER,)])
@pytest.mark.parametrize(
    "group_type, extra",
    [
        (DeductiveGroup, {}),
        (InductiveGroup, {"kind": "reasons", "order": IdeaOrder.TIME}),
    ],
)
def test_a_group_of_fewer_than_two_ideas_is_refused(
    group_type: type, extra: dict, ideas: tuple[Leaf, ...]
) -> None:
    """
    No idea, or one alone, groups nothing, whichever way it would be argued.
    """
    with pytest.raises(TooFewSupportingIdeas):
        group_type(question="Why?", ideas=ideas, **extra)


def test_an_idea_in_two_places_of_one_pyramid_is_refused() -> None:
    """
    Each idea has one place in the pyramid.
    """
    with pytest.raises(IdeaInTwoPlaces):
        Pyramid(
            introduction=Introduction(situation="S.", complication="C.", question="Q?"),
            governing_thought=Point(
                statement="A.",
                support=InductiveGroup(
                    question="Why?",
                    kind="reasons",
                    order=IdeaOrder.STRUCTURE,
                    ideas=(
                        SLOWER,
                        Point(
                            statement="B.",
                            support=DeductiveGroup(
                                question="How so?", ideas=(SLOWER, HOLDS_CUPS)
                            ),
                        ),
                    ),
                ),
            ),
        )
