"""
A pyramid drawn as still slides: each scene a point over the labelled rows under it,
held while its lines are said.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import timedelta

from krrood_image.coordinates import ImagePoint
from krrood_image.image import ColorImage

from krrollywood.frame import Resolution
from krrollywood.lettering import FontFace
from krrollywood.narration import NarratedLine
from krrollywood.pyramid import (
    EvidencedIdea,
    MintoPyramid,
    PyramidEvidence,
    PyramidIntroduction,
    SummarisingIdea,
)
from krrollywood.pyramid_storyboard import PyramidLook
from krrollywood.slides import HeldSlide
from krrollywood.theme import VideoTheme
from krrollywood.typesetting import Anchor, TextSize, Typesetting

# %% a slide of a point and its rows


@dataclass(frozen=True, kw_only=True)
class PyramidSlideRow:
    """
    One row of a pyramid's slide: a short label on its left and what it says.
    """

    label: str
    """
    What the row is, such as its number or "Situation".
    """

    text: str
    """
    What it says, broken into lines where it is too wide.
    """


@dataclass(kw_only=True)
class PyramidPointSlide(HeldSlide):
    """
    A small label, a point in large bold letters and labelled rows under it, as one
    column centred in the room above the subtitles.
    """

    rows: tuple[PyramidSlideRow, ...]
    """
    The rows, from the top down.
    """

    point: str | None = None
    """
    The point the rows are under; none for rows alone.
    """

    label: str | None = None
    """
    What is written small over the point, such as the question it answers; none for
    nothing.
    """

    held_for: timedelta = field(default=timedelta(seconds=1), kw_only=True)
    """
    How long the slide is held before it grows to hold its lines.
    """

    resolution: Resolution = field(default_factory=Resolution.standard)
    """
    The size of the slide.
    """

    theme: VideoTheme = field(default_factory=VideoTheme.neutral)
    """
    The colours and fonts it is drawn in.
    """

    column_width: int = 1000
    """
    Pixels the column is wide.
    """

    label_gap: int = 24
    """
    Pixels between the widest of the rows' labels and the rows' text.
    """

    gap: int = 22
    """
    Pixels between one block of text and the next.
    """

    def frame_at(self, *, moment: timedelta) -> ColorImage:
        """
        :param moment: A moment of the slide, from its start.
        :return: The slide, the same at every moment.
        """
        label = replace(
            self.theme.typesetting(size=TextSize.LABEL, face=FontFace.BOLD),
            color=self.theme.muted,
        )
        point = self.theme.typesetting(size=TextSize.CLAIM, face=FontFace.BOLD)
        row_label = replace(
            self.theme.typesetting(size=TextSize.BODY, face=FontFace.BOLD),
            color=self.theme.accent,
        )
        row_text = self.theme.typesetting(size=TextSize.BODY)
        label_width = (
            max((row_label.text_width(text=row.label) for row in self.rows), default=0)
            + self.label_gap
        )
        text_width = self.column_width - label_width
        blocks: list[tuple[Typesetting, str]] = []
        if self.label is not None:
            blocks.append(
                (label, label.wrapped(text=self.label, width=self.column_width))
            )
        if self.point is not None:
            blocks.append(
                (point, point.wrapped(text=self.point, width=self.column_width))
            )
        wrapped_rows = [
            row_text.wrapped(text=row.text, width=text_width) for row in self.rows
        ]
        height = sum(
            self.block_height(setting=setting, text=text) for setting, text in blocks
        )
        height += sum(
            self.block_height(setting=row_text, text=text) for text in wrapped_rows
        )
        height += self.gap * (len(blocks) + len(wrapped_rows) - 1)
        left = (self.resolution.width - self.column_width) / 2
        top = max(
            float(self.resolution.margin), (self.resolution.stage_height - height) / 2
        )
        frame = self.theme.blank_page(resolution=self.resolution)
        for setting, text in blocks:
            frame = setting.written(
                frame=frame,
                text=text,
                at=ImagePoint(x=left, y=top),
                anchor=Anchor.LEFT_TOP,
            )
            top += self.block_height(setting=setting, text=text) + self.gap
        for row, text in zip(self.rows, wrapped_rows):
            frame = row_label.written(
                frame=frame,
                text=row.label,
                at=ImagePoint(x=left, y=top),
                anchor=Anchor.LEFT_TOP,
            )
            frame = row_text.written(
                frame=frame,
                text=text,
                at=ImagePoint(x=left + label_width, y=top),
                anchor=Anchor.LEFT_TOP,
            )
            top += self.block_height(setting=row_text, text=text) + self.gap
        return frame

    @staticmethod
    def block_height(*, setting: Typesetting, text: str) -> float:
        """
        :param setting: What the text is written in.
        :param text: The text, broken into lines.
        :return: About how many pixels tall it is written.
        """
        lines = text.count("\n") + 1
        return lines * setting.size * 1.2 + (lines - 1) * setting.row_spacing


# %% the look


@dataclass(kw_only=True)
class PyramidSlideLook(PyramidLook):
    """
    A pyramid drawn as still slides, each showing at once everything said over it.
    """

    resolution: Resolution = field(default_factory=Resolution.standard)
    """
    The size of the slides.
    """

    theme: VideoTheme = field(default_factory=VideoTheme.neutral)
    """
    The colours and fonts they are drawn in.
    """

    def introduction(
        self, *, introduction: PyramidIntroduction, lines: tuple[NarratedLine, ...]
    ) -> PyramidPointSlide:
        return self.slide(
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
            )
        )

    def grouping(
        self, *, idea: SummarisingIdea, lines: tuple[NarratedLine, ...]
    ) -> PyramidPointSlide:
        return self.slide(
            label=idea.support.question,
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
        return self.slide(
            label=self.wording.evidence,
            point=idea.statement,
            rows=tuple(
                PyramidSlideRow(
                    label=self.wording.evidence_label(evidence=fact), text=fact.fact
                )
                for fact in facts
            ),
        )

    def recap(
        self, *, pyramid: MintoPyramid, lines: tuple[NarratedLine, ...]
    ) -> PyramidPointSlide:
        return self.slide(
            label=self.wording.recap,
            point=pyramid.governing_thought.statement,
            rows=tuple(
                PyramidSlideRow(label=label, text=idea.statement)
                for label, idea in zip(
                    self.wording.idea_labels(grouping=pyramid.key_line),
                    pyramid.key_line.ideas,
                )
            ),
        )

    def slide(
        self,
        *,
        rows: tuple[PyramidSlideRow, ...],
        point: str | None = None,
        label: str | None = None,
    ) -> PyramidPointSlide:
        """
        :param rows: The rows, from the top down.
        :param point: The point over them, if any.
        :param label: What is written small over the point, if anything.
        :return: The slide, in this look's size and theme.
        """
        return PyramidPointSlide(
            rows=rows,
            point=point,
            label=label,
            resolution=self.resolution,
            theme=self.theme,
        )
