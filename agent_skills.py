"""
The skills of this repository, which ``krrood skills`` writes into the ``SKILL.md`` each
names. They ship in the Claude Code plugin in ``claude-plugin``.
"""

from __future__ import annotations

from pathlib import Path

from krrood.development_tools.agents.rule import CodeReference, Section
from krrood.development_tools.agents.skill import AgentTool, Skill
from krrood.patterns.classproperty import classproperty

from krrollywood.deck.pyramid import PyramidDeckLook
from krrollywood.deck.slides import TitleSlide
from krrollywood.deck.style import PredefinedDeckTheme
from krrollywood.encoding import VideoFile
from krrollywood.exceptions import (
    IdeaInTwoPlaces,
    NarrationOverrun,
    TooFewSupportingIdeas,
)
from krrollywood.footage import ViewOfTheRun
from krrollywood.footage_playback import FootagePlayback
from krrollywood.production import Subtitling, VideoProduction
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
from krrollywood.pyramid_map import PyramidMap
from krrollywood.pyramid_paintings import ManimPyramidLook
from krrollywood.pyramid_slides import PyramidSlideLook
from krrollywood.pyramid_storyboard import PyramidNarrative, PyramidWording
from krrollywood.slides import FormulaSlide, SingleFrameSlide, TabularDataSlide
from krrollywood.theme import PredefinedVideoTheme

# %% pyramid video


class ConversationRules(Section):
    """
    How the skill talks with the author.
    """

    ONE_PART_AT_A_TIME = (
        "Ask one part at a time, and give the author your draft of it to correct: most "
        "authors know what they want to say but not how the principle phrases it"
    )

    SAY_BACK_AND_CHECK = (
        "After each part, say back what you have, then check it against the rules of "
        "that part. Name a broken rule and propose a fix; never fix it silently"
    )

    WHOSE_RULE = (
        "Each rule below says whose it is",
        (
            "*The package's*: krrollywood raises when it is broken, so the file "
            "cannot be written while one is",
            "*The author's*: a judgment. Put the question, and accept the author's "
            "answer",
        ),
    )

    KEEP_AN_OUTLINE = (
        "Keep a running outline of the pyramid in the conversation, indented by "
        "level, so the author always sees the whole"
    )

    WORK_TOP_DOWN = (
        "Go top down, one branch at a time, left to right, in the order the video "
        "tells it: the audience, the introduction, the governing thought, then each "
        "grouping down to its evidence"
    )


class AudienceRules(Section):
    """
    Who watches the video, which everything below is judged against.
    """

    ASK_FOR_THE_AUDIENCE = (
        "Ask who watches the video, what they already know, and what they are to "
        "think or do afterwards. The situation is what *they* know; the question is "
        "the one *they* would ask"
    )

    ASK_FOR_THE_LENGTH = (
        "Ask how long the video may be. Every idea and every fact is one line of "
        "narration, about five seconds each"
    )


class IntroductionRules(Section):
    """
    What leads the audience to the question.
    """

    IN_THIS_ORDER = (
        f"Draft and agree the parts of the {CodeReference(target=PyramidIntroduction).path}, "
        "in this order"
    )

    SITUATION = (
        "`situation`: what the audience already knows and agrees with",
        (
            "*The author's*: it tells the audience nothing new and nothing they would "
            "dispute. Something they would dispute is a complication",
        ),
    )

    COMPLICATION = (
        "`complication`: what changed in that situation, which raises a question",
        ("*The author's*: it is a change, a problem or something new, not the answer",),
    )

    QUESTION = (
        "`question`: the question the complication raises, which the governing thought "
        "answers",
        (
            "*The author's*: it is the one the audience would ask, and there is only one",
        ),
    )


class GoverningThoughtRules(Section):
    """
    The answer on top of the pyramid.
    """

    AGREE_ON_IT_FIRST = (
        f"The governing thought is a {CodeReference(target=SummarisingIdea).path}: the "
        "answer to the question, at the top. Agree on it before anything under it, "
        "since every idea below exists to support it"
    )

    ANSWERS_THE_QUESTION = (
        "*The author's*: it answers the introduction's question exactly as asked"
    )

    SAYS_SOMETHING = (
        '*The author\'s*: it says something. "There are three issues" announces a '
        'list; "Fix the pump first" says something'
    )


class GroupingRules(Section):
    """
    The ideas under a point, which answer the question the point raises. The grouping
    under the governing thought is the key line.
    """

    SETTLE_THE_QUESTION = (
        'Settle the `question` the point above raises in the audience, often "Why?" '
        'or "How?"'
    )

    SETTLE_THE_KIND = (
        f"Settle whether it is a {CodeReference(target=InductiveGrouping).path}, ideas "
        f"of one kind side by side, or a {CodeReference(target=DeductiveGrouping).path}, "
        "a chain whose last idea follows from the ones before"
    )

    AT_LEAST_TWO = (
        "*The package's*: a grouping has at least two ideas "
        f"({CodeReference(target=TooFewSupportingIdeas).name}). A point with one idea "
        "under it is that idea, said twice"
    )

    AT_MOST_FIVE = (
        "*The author's*: a grouping holds no more than about five ideas. More are hard "
        "to follow; group them under points of their own"
    )

    ANSWER_THE_QUESTION = (
        "*The author's*: the ideas answer the point's question, and nothing else"
    )

    POINT_SUMS_UP = (
        "*The author's*: the point sums up its grouping. It says what the ideas "
        "together mean, not more and not less"
    )


class InductiveGroupingRules(Section):
    """
    Ideas of one kind side by side.
    """

    @classproperty
    def parent(cls) -> type[Section]:
        """
        A kind of grouping, so under the rules of every grouping.
        """
        return GroupingRules

    KIND = (
        '`kind`: the plural noun each idea is one of, such as "reasons", "steps" or '
        '"risks"',
        (
            "*The author's*: every idea is one of that kind. If one is not, the kind is "
            "wrong or the idea belongs elsewhere",
        ),
    )

    ORDER = (
        f"`order`: by `{InductiveOrder.__name__}.{InductiveOrder.TIME.name}` (steps), "
        f"`{InductiveOrder.STRUCTURE.name}` (the parts of a whole) or "
        f"`{InductiveOrder.DEGREE.name}` (the most important first)",
        ("*The author's*: the ideas are in that order",),
    )

    MUTUALLY_EXCLUSIVE_AND_COLLECTIVELY_EXHAUSTIVE = (
        "*The author's*: the ideas are mutually exclusive and collectively "
        "exhaustive. No two overlap, and together they leave "
        "out nothing the point claims"
    )


class DeductiveGroupingRules(Section):
    """
    A chain of reasoning: the premises, then the conclusion, its last idea.
    """

    @classproperty
    def parent(cls) -> type[Section]:
        """
        A kind of grouping, so under the rules of every grouping.
        """
        return GroupingRules

    CONCLUSION_FOLLOWS = (
        "*The author's*: the conclusion follows from the premises. Typically these are "
        "a statement about the world, a statement about the case at hand, and what "
        "follows"
    )

    AT_MOST_FOUR = (
        "*The author's*: a chain has no more than four ideas. A longer argument is "
        "better told inductively, the reasons side by side"
    )

    POINT_RESTS_ON_THE_CONCLUSION = (
        "*The author's*: the point above rests on the conclusion. It says what the "
        'chain establishes, often "since" the reason'
    )


class IdeaRules(Section):
    """
    One statement of the pyramid.
    """

    SUMMARISING_OR_EVIDENCED = (
        "For each idea, ask whether it needs ideas under it or whether evidence bears "
        "it out",
        (
            f"With ideas under it, it is a {CodeReference(target=SummarisingIdea).path}, "
            "and its grouping is settled next",
            f"Borne out by evidence, or needing no showing, it is a "
            f"{CodeReference(target=EvidencedIdea).path}",
        ),
    )

    SAYS_SOMETHING = (
        "*The author's*: the `statement` is a whole sentence that says something. A "
        'title such as "Costs" says nothing; "Costs fall by a third" does'
    )

    ONE_PLACE = (
        "*The package's*: an idea stands in one place only "
        f"({CodeReference(target=IdeaInTwoPlaces).name}). It raises only for an idea "
        "equal in everything, its evidence or grouping too"
    )

    NO_STATEMENT_TWICE = (
        "*The author's*: no statement is said in two places. Two ideas with one "
        "statement but other evidence, or one with ideas under it and one without, "
        "pass the package's check, so look for them yourself"
    )


class EvidenceRules(Section):
    """
    What bears out an idea at the bottom of the pyramid.
    """

    SOME_NEED_NONE = (
        "Ask what bears out each idea at the bottom. Some need no showing; they are "
        "said with their grouping"
    )

    FACT = (
        f"A fact is a {CodeReference(target=PyramidEvidence).path}: its `fact` is "
        "said, and its `source`, such as an experiment or a paper, is written on "
        "screen and not said"
    )

    EXHIBIT = (
        f"An exhibit is a {CodeReference(target=PyramidExhibit).path}: a video the "
        "author makes, shown while its fact is said",
        (
            f"A table: {CodeReference(target=TabularDataSlide).path}",
            f"Footage: {CodeReference(target=VideoFile).path} of a recording, or a "
            f"stretch of it with {CodeReference(target=ViewOfTheRun).path} and "
            f"{CodeReference(target=FootagePlayback).path}",
            f"A picture: {CodeReference(target=SingleFrameSlide).path}",
            f"A formula, typeset with LaTeX: {CodeReference(target=FormulaSlide).path}",
        ),
    )

    EXHIBIT_SHOWS_ITS_FACT = "*The author's*: an exhibit shows that very fact"

    FOOTAGE_LASTS = (
        "Footage keeps its own length: it lasts at least as long as its fact is said, "
        f"or the production raises {CodeReference(target=NarrationOverrun).name}"
    )

    DOUBTED_CLAIMS = (
        "*The author's*: every idea at the bottom that makes a claim the audience may "
        "doubt has evidence"
    )


class WholePyramidRules(Section):
    """
    The check once the pyramid is complete.
    """

    CHECK_EVERY_RULE_AGAIN = (
        "Show the whole outline, and go through every rule above once more over the "
        "whole pyramid. Pay most attention to the rules that span levels: does each "
        "point sum up its grouping, and does any statement stand in two places?"
    )

    HOW_THE_VIDEO_TELLS_IT = (
        f"{CodeReference(target=PyramidNarrative).path} tells it from the top down; "
        "say so, with the length it comes to",
        (
            "The introduction",
            "The governing thought with the key line",
            "Each summarising idea with its grouping, in reading order",
            "Each idea at the bottom that has evidence: its facts, then one scene per "
            "exhibit",
            "A recap: the key line, then the governing thought",
        ),
    )


class LookRules(Section):
    """
    What is made and how it looks, which is the author's choice.
    """

    VIDEO_OR_DECK = (
        "Ask whether the author wants a narrated video, a lecture deck (.pptx and "
        ".pdf), or both",
        (
            f"A deck is drawn by {CodeReference(target=PyramidDeckLook).path}: the same "
            "parts in the same order as the video's scenes, one slide each, with what "
            "the video says over them as speaker notes. It needs the `deck` extra",
            f"A deck's theme is one of {CodeReference(target=PredefinedDeckTheme).path}: "
            "`UNI_BREMEN`, `NEUTRAL` or `DARK`",
            f"Ask what the deck's {CodeReference(target=TitleSlide).path} says: course, "
            "title, people, place and date",
        ),
    )

    NEVER_PICK_IT = (
        "For a video, ask which look it takes, and never pick one for the author",
        (
            f"Still slides: {CodeReference(target=PyramidSlideLook).path}, a point over "
            "labelled rows. It needs nothing beyond krrollywood",
            f"Animated scenes: {CodeReference(target=ManimPyramidLook).path}, revealing "
            "a card with each line. It needs the `animation` extra, and cairo and "
            "pango on the machine",
        ),
    )

    THEME = (
        f"Ask for the theme, one of {CodeReference(target=PredefinedVideoTheme).path}: "
        "`NEUTRAL`, dark on white, `DARK`, or `UNI_BREMEN`, to match a lecture deck "
        "(set in Liberation, so its animated scenes need `fonts-liberation`)"
    )

    PYRAMID_MAP = (
        "Ask whether every scene shows a map of the pyramid in its top right corner, "
        "lighting where in the argument the video stands",
        (
            f"Pass a {CodeReference(target=PyramidMap).path} in the theme's colours to "
            "the look as `pyramid_map=`. The look's own scenes keep clear of it",
            "It is drawn over the author's exhibits too: tell the author to leave their "
            "top right corner free",
        ),
    )

    SUBTITLES = (
        "Ask whether subtitles are burned in, the default, or a track the viewer can "
        f"switch off (`{Subtitling.__name__}.{Subtitling.SOFT.name}`)"
    )

    WORDING = (
        "Labels in another language than English are a "
        f"{CodeReference(target=PyramidWording).path}"
    )


class VideoFileRules(Section):
    """
    The one Python file that makes the video, the deck, or both.
    """

    WHERE = "Ask where the file goes, and its name"

    SHAPE = (
        "Write it in the shape of `example_video.py`, next to this file",
        (
            "A docstring that says what the video tells, and how to run it",
            "`AUDIENCE`, as agreed",
            "One constant per exhibit, built before the pyramid, from the paths the "
            "author gives. Leave a `TODO` the author can see for anything they still "
            "have to make",
            f"`pyramid()`, which builds the whole {CodeReference(target=MintoPyramid).path}, "
            "nested as agreed",
            "`production(*, voice)`, which builds the look, then "
            f"`{PyramidNarrative.__name__}(pyramid=..., look=...).storyboard()`, then the {CodeReference(target=VideoProduction).path}",
            '`if __name__ == "__main__":`, which writes the video next to the file',
        ),
    )

    DECK_SHAPE = (
        "For a deck, write it in the shape of `example_deck.py`, next to this file",
        (
            "In place of `production`, `deck()`, which builds the title slide, then "
            f"`{PyramidDeckLook.__name__}(theme=THEME).deck(pyramid=..., title=..., "
            "author=..., opening=[title slide])`",
            '`if __name__ == "__main__":`, which writes the `.pptx` and the `.pdf` '
            "next to the file",
            "For both, write one file with `production(*, voice)` and `deck()`, and a "
            "main block that makes both",
        ),
    )

    ANIMATED_LOOK_SHARES_THE_VOICE = (
        "For the animated look, `production` builds the look with the voice it gives "
        "the production, since each scene is paced by its own lines: "
        f"`{ManimPyramidLook.__name__}(voice=voice, theme=THEME)`"
    )

    NOTHING_IN_THE_PACKAGE = (
        "Pass every argument by keyword, as krrollywood does. Nothing about this video "
        "goes into the krrollywood package: everything it needs is in this one file"
    )

    CHECK_IT_BUILDS = (
        'Check the file builds its pyramid with `python -c "import runpy; '
        "runpy.run_path('<file>', run_name='check')['pyramid']()\"`. This catches the "
        "package's rules, but not a statement said twice with other evidence"
    )

    HOW_TO_MAKE_IT = (
        "For a video, tell the author that `python <file>` makes it, and needs the "
        "narrator (`pip install krrollywood[narrator]` and the Kokoro model files, as "
        "krrollywood's README says). Making a video takes minutes, so run it only when "
        "they ask"
    )

    HOW_TO_MAKE_THE_DECK = (
        "A deck needs `pip install krrollywood[deck]` and is written in seconds: for a "
        "deck alone, run the file once it builds, and tell the author where the "
        "`.pptx` and `.pdf` are. A file that makes both also makes the video, so run "
        "it only when they ask"
    )


class PyramidVideoSkill(Skill):
    """
    Building a video's message as Minto's pyramid with its author, then writing the
    Python file that makes the video.
    """

    @classproperty
    def path(cls) -> Path:
        return Path("claude-plugin/skills/pyramid-video/SKILL.md")

    @classproperty
    def description(cls) -> str:
        return (
            "Build a narrated video's or a lecture deck's message as a Minto pyramid by "
            "chatting with its author, check the principle's rules as it grows, then "
            "write the one Python file that makes the video or the deck (.pptx and "
            ".pdf) with krrollywood. Use when someone wants to plan, outline or make an "
            "explainer, results or decision video or deck with krrollywood, or to "
            "structure a message by the Pyramid Principle."
        )

    @classproperty
    def allowed_tools(cls) -> list[AgentTool]:
        return [AgentTool.READ, AgentTool.WRITE, AgentTool.EDIT, AgentTool.GLOB]

    @classproperty
    def introduction(cls) -> str:
        return (
            "You build the message with its author, one level at a time, then write one "
            "Python file that turns it into a video, a lecture deck, or both, with "
            "krrollywood. The "
            "author decides what is said and how it looks; you ask, propose wording, "
            "and hold the message to the rules below.\n\n"
            "Each section below is one step of the conversation, in order. "
            "`example_video.py`, next to this file, is the shape of the file you write "
            "for a video, and `example_deck.py` for a deck."
        )

    @classproperty
    def sections(cls) -> list[type[Section]]:
        return [
            ConversationRules,
            AudienceRules,
            IntroductionRules,
            GoverningThoughtRules,
            GroupingRules,
            IdeaRules,
            EvidenceRules,
            WholePyramidRules,
            LookRules,
            VideoFileRules,
        ]
