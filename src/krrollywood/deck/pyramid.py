"""
A pyramid drawn as a lecture deck: the parts its video tells, in the same order, as
slides, each with what is said over it as its speaker notes.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image
from typing_extensions import ClassVar

from krrollywood.cache import SceneCache
from krrollywood.deck.components import Caption
from krrollywood.deck.deck import Deck
from krrollywood.deck.elements import Element, Paragraph, Picture, TextFrame
from krrollywood.deck.geometry import Length, Position, Rectangle, Size
from krrollywood.deck.slides import Slide
from krrollywood.deck.style import DeckTheme, PredefinedDeckTheme
from krrollywood.lettering import FontFace, FontFiles
from krrollywood.narration import NarratedLine
from krrollywood.pyramid import (
    EvidencedIdea,
    MintoPyramid,
    PyramidEvidence,
    PyramidExhibit,
    PyramidIntroduction,
    SummarisingIdea,
)
from krrollywood.pyramid_slides import PyramidSlideRow
from krrollywood.pyramid_storyboard import PyramidPresentation

# %% the slides


@dataclass(kw_only=True)
class PyramidPointSlide(Slide):
    """
    A point in bold and labelled rows under it, each label over its row's text.
    """

    rows: tuple[PyramidSlideRow, ...]
    """
    The rows, from the top down.
    """

    point: str | None = None
    """
    The markup of the point the rows are under; none for rows alone.
    """

    text_area: Rectangle = Rectangle(left=0.45, top=1.2, width=12.4, height=5.5)
    """
    The area the point and the rows are set into.
    """

    point_font_size: float = 24
    """
    The font size of the point, in points.
    """

    label_font_size: float = 15
    """
    The font size of the rows' labels, in points.
    """

    font_size: float = 20
    """
    The font size of the rows' text, in points.
    """

    row_indent: float = 0.4
    """
    How far a row's text is indented under its label, in inch.
    """

    shrink_step: float = 0.9
    """
    The share the letters are made smaller by at each step, while the text is too
    tall for its area.
    """

    smallest_scale: float = 0.6
    """
    The smallest share of their own sizes the letters are made; text still too tall at
    that size runs past its area.
    """

    measuring_resolution: ClassVar[int] = 10
    """
    How many pixels to a point the text is measured at, so rounding the font's size to
    whole pixels changes its widths little.
    """

    font_files: FontFiles = field(default_factory=FontFiles.from_environment)
    """
    Where the fonts the text is measured in are found.
    """

    def content(self, *, page_size: Size, theme: DeckTheme) -> list[Element]:
        scale = self.scale(theme=theme)
        return [
            TextFrame(
                area=self.text_area,
                paragraphs=self.paragraphs(scale=scale, theme=theme),
                font_size=self.font_size * scale,
            )
        ]

    def scale(self, *, theme: DeckTheme) -> float:
        """
        :param theme: The theme of the deck the slide is drawn in.
        :return: The share of their own sizes the letters are set at: the largest, in
            steps of :attr:`shrink_step`, at which the text fits its area, but no
            smaller than :attr:`smallest_scale`.
        """
        scale = 1.0
        while (
            self.height(scale=scale, theme=theme) > self.text_area.height
            and scale * self.shrink_step >= self.smallest_scale
        ):
            scale *= self.shrink_step
        return scale

    def paragraphs(self, *, scale: float, theme: DeckTheme) -> list[Paragraph]:
        """
        :param scale: The share of their own sizes the letters are set at.
        :param theme: The theme of the deck the slide is drawn in.
        :return: The point, then each row's label and text, at that scale.
        """
        paragraphs = []
        if self.point is not None:
            paragraphs.append(
                Paragraph(
                    text=self.point,
                    bold=True,
                    font_size=self.point_font_size * scale,
                    color=theme.text,
                    space_after=18 * scale,
                )
            )
        for row in self.rows:
            paragraphs.append(
                Paragraph(
                    text=row.label,
                    bold=True,
                    font_size=self.label_font_size * scale,
                    color=theme.accent,
                    space_after=2 * scale,
                )
            )
            paragraphs.append(
                Paragraph(
                    text=row.text,
                    indent=self.row_indent,
                    font_size=self.font_size * scale,
                    color=theme.text,
                    space_after=12 * scale,
                )
            )
        return paragraphs

    def height(self, *, scale: float, theme: DeckTheme) -> float:
        """
        :param scale: The share of their own sizes the letters are set at.
        :param theme: The theme of the deck the slide is drawn in.
        :return: About how tall the text is, in inch, broken into lines at the width of
            its area as the renderers break it.
        """
        paragraphs = self.paragraphs(scale=scale, theme=theme)
        points = sum(
            self.line_count(paragraph=paragraph, theme=theme)
            * paragraph.font_size
            * paragraph.line_spacing
            + paragraph.space_after
            for paragraph in paragraphs
        ) - (paragraphs[-1].space_after if paragraphs else 0)
        return points / Length.points_per_inch

    def line_count(self, *, paragraph: Paragraph, theme: DeckTheme) -> int:
        """
        :param paragraph: A paragraph of the slide, with its font size set.
        :param theme: The theme of the deck the slide is drawn in.
        :return: How many lines the paragraph breaks into, word by word, at the width of
            the area less its indent.
        """
        face = FontFace.BOLD if paragraph.bold else FontFace.REGULAR
        font = theme.typeface.image_font(
            face=face,
            size=round(paragraph.font_size * self.measuring_resolution),
            files=self.font_files,
        )
        width = (
            Length(inches=self.text_area.width - paragraph.indent).points
            * self.measuring_resolution
        )
        text = "".join(run.text for run in paragraph.markup.runs(theme=theme))
        lines, line = 1, ""
        for word in text.split():
            tried = f"{line} {word}" if line else word
            if line and font.getlength(tried) > width:
                lines, line = lines + 1, word
            else:
                line = tried
        return lines


@dataclass(kw_only=True)
class PyramidExhibitSlide(Slide):
    """
    A fact in bold over a picture of the exhibit that shows it, and the exhibit's source
    under the picture.
    """

    fact: str
    """
    The markup of the fact the exhibit shows.
    """

    picture: Path
    """
    The picture of the exhibit.
    """

    source: str | None = None
    """
    Where the exhibit comes from; none for nothing under the picture.
    """

    text_area: Rectangle = Rectangle(left=0.45, top=1.2, width=12.4, height=5.5)
    """
    The area the fact, the picture and the source share.
    """

    fact_height: float = 1.0
    """
    How much of the area's height the fact takes, in inch.
    """

    caption_height: float = 0.35
    """
    How much of the area's height the source takes, in inch.
    """

    font_size: float = 24
    """
    The font size of the fact, in points.
    """

    def content(self, *, page_size: Size, theme: DeckTheme) -> list[Element]:
        area = self.text_area
        fact = TextFrame(
            area=Rectangle(
                left=area.left, top=area.top, width=area.width, height=self.fact_height
            ),
            paragraphs=[
                Paragraph(text=self.fact, bold=True, color=theme.text, space_after=0)
            ],
            font_size=self.font_size,
        )
        room = Rectangle(
            left=area.left,
            top=area.top + self.fact_height,
            width=area.width,
            height=area.height - self.fact_height - self.caption_height,
        )
        with Image.open(self.picture) as image:
            pixel_width, pixel_height = image.size
        width = min(room.width, room.height * pixel_width / pixel_height)
        height = width * pixel_height / pixel_width
        left = room.left + (room.width - width) / 2
        elements: list[Element] = [
            fact,
            Picture(
                path=self.picture,
                position=Position(x=left, y=room.top),
                width=width,
                height=height,
            ),
        ]
        if self.source is not None:
            elements.append(
                Caption(
                    area=Rectangle(
                        left=left,
                        top=room.top + height,
                        width=width,
                        height=self.caption_height,
                    ),
                    text=self.source,
                )
            )
        return elements


# %% the look


@dataclass(kw_only=True)
class PyramidDeckLook(PyramidPresentation[Slide]):
    """
    A pyramid drawn as the slides of a lecture deck. Each slide is titled with the
    question its point answers, or with the wording's label for the introduction,
    evidence and the recap, and its speaker notes are the lines its video says over
    the same part, one paragraph per line.
    """

    theme: DeckTheme = PredefinedDeckTheme.UNI_BREMEN
    """
    The colours and fonts the deck is drawn in.
    """

    exhibits: SceneCache = field(
        default_factory=lambda: SceneCache(name="pyramid_exhibits")
    )
    """
    Where the pictures of exhibits are kept, by what they show.
    """

    def deck(
        self,
        *,
        pyramid: MintoPyramid,
        title: str,
        author: str,
        opening: list[Slide] | None = None,
    ) -> Deck:
        """
        :param pyramid: The message told.
        :param title: The title stored in the deck's files.
        :param author: The author stored in the deck's files.
        :param opening: Slides before the pyramid's, such as a title slide; none for
            none.
        :return: The opening slides, then a slide per part of the pyramid, in the
            sections introduction, answer and recap.
        """
        slides = [
            *(opening or []),
            *(part.drawn for part in self.parts(pyramid=pyramid)),
        ]
        return Deck(
            title=title,
            author=author,
            slides=slides,
            sections=[
                self.wording.introduction,
                self.wording.answer,
                self.wording.recap,
            ],
            theme=self.theme,
        )

    def introduction(
        self, *, introduction: PyramidIntroduction, lines: tuple[NarratedLine, ...]
    ) -> PyramidPointSlide:
        return PyramidPointSlide(
            title=self.wording.introduction,
            section=self.wording.introduction,
            notes=self.notes(lines=lines),
            rows=(
                PyramidSlideRow(
                    label=self.wording.situation, text=introduction.situation
                ),
                PyramidSlideRow(
                    label=self.wording.complication, text=introduction.complication
                ),
                PyramidSlideRow(
                    label=self.wording.question, text=introduction.question
                ),
            ),
        )

    def grouping(
        self, *, idea: SummarisingIdea, lines: tuple[NarratedLine, ...]
    ) -> PyramidPointSlide:
        return PyramidPointSlide(
            title=idea.support.question,
            section=self.wording.answer,
            notes=self.notes(lines=lines),
            point=idea.statement,
            rows=tuple(
                PyramidSlideRow(label=label, text=below.statement)
                for label, below in zip(
                    self.wording.idea_labels(grouping=idea.support), idea.support.ideas
                )
            ),
        )

    def evidenced_idea(
        self,
        *,
        idea: EvidencedIdea,
        facts: tuple[PyramidEvidence, ...],
        lines: tuple[NarratedLine, ...],
    ) -> PyramidPointSlide:
        return PyramidPointSlide(
            title=self.wording.evidence,
            section=self.wording.answer,
            notes=self.notes(lines=lines),
            point=idea.statement,
            rows=tuple(
                PyramidSlideRow(
                    label=self.wording.evidence_label(evidence=fact), text=fact.fact
                )
                for fact in facts
            ),
        )

    def exhibit(
        self, *, exhibit: PyramidExhibit, lines: tuple[NarratedLine, ...]
    ) -> PyramidExhibitSlide:
        return PyramidExhibitSlide(
            title=self.wording.evidence,
            section=self.wording.answer,
            notes=self.notes(lines=lines),
            fact=exhibit.fact,
            picture=self.picture_of(exhibit=exhibit),
            source=exhibit.source,
        )

    def recap(
        self, *, pyramid: MintoPyramid, lines: tuple[NarratedLine, ...]
    ) -> PyramidPointSlide:
        return PyramidPointSlide(
            title=self.wording.recap,
            section=self.wording.recap,
            notes=self.notes(lines=lines),
            point=pyramid.governing_thought.statement,
            rows=tuple(
                PyramidSlideRow(label=label, text=idea.statement)
                for label, idea in zip(
                    self.wording.idea_labels(grouping=pyramid.key_line),
                    pyramid.key_line.ideas,
                )
            ),
        )

    @staticmethod
    def notes(*, lines: tuple[NarratedLine, ...]) -> str:
        """
        :param lines: What is said over a part.
        :return: The speaker notes: one paragraph per line, as written.
        """
        return "\n\n".join(line.written for line in lines)

    def picture_of(self, *, exhibit: PyramidExhibit) -> Path:
        """
        :param exhibit: Evidence shown as a video.
        :return: The picture file of the video's middle frame, kept under a name of
            what it shows.
        """
        video = exhibit.exhibit
        frame = video.frame_at(moment=video.duration / 2)
        key = hashlib.sha256(
            repr(frame.pixels.shape).encode() + frame.pixels.tobytes()
        ).hexdigest()
        self.exhibits.keep_picture(key=key, picture=frame)
        return self.exhibits.picture_file(key=key)
