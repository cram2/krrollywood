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
from krrollywood.theme import PredefinedVideoTheme, VideoTheme
from krrollywood.typesetting import Anchor, TextSize, Typesetting

# %% a slide of a point and its rows


@dataclass(frozen=True, kw_only=True)
class PyramidSlideLayout:
    """
    A pyramid slide's text at one size, broken into lines to fit its column.
    """

    blocks: tuple[tuple[Typesetting, str], ...]
    """
    The label and the point, those the slide has, each with what it is written in.
    """

    row_label: Typesetting
    """
    What the rows' labels are written in.
    """

    row_text: Typesetting
    """
    What the rows' text is written in.
    """

    label_width: float
    """
    Pixels from the column's left edge to the rows' text.
    """

    labels: tuple[str, ...]
    """
    Each row's label, broken into lines.
    """

    texts: tuple[str, ...]
    """
    Each row's text, broken into lines.
    """

    row_heights: tuple[float, ...]
    """
    How tall each row is: the taller of its label and its text, in pixels.
    """

    height: float
    """
    How tall the whole column is, in pixels.
    """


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

    theme: VideoTheme = PredefinedVideoTheme.NEUTRAL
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

    widest_label_share: float = 1 / 3
    """
    The share of the column the rows' labels may take; a longer label, such as a long
    source, breaks into lines within it.
    """

    shrink_step: float = 0.9
    """
    The share the letters are made smaller by at each step, while the column is too
    tall for the room above the subtitles.
    """

    clear_above: float = 0.0
    """
    How far down from the top of the slide nothing is written, in pixels, such as to
    keep a pyramid's map clear; the margin is kept clear in any case.
    """

    smallest_scale: float = 0.6
    """
    The smallest share of their own sizes the letters are made; a column still too tall
    at that size runs into the subtitles.
    """

    def frame_at(self, *, moment: timedelta) -> ColorImage:
        """
        :param moment: A moment of the slide, from its start.
        :return: The slide, the same at every moment, its letters made smaller where
            the column would otherwise run into the subtitles.
        """
        highest = max(float(self.resolution.margin), self.clear_above)
        room = self.resolution.stage_height - self.resolution.margin - highest
        scale = 1.0
        layout = self.layout(scale=scale)
        while layout.height > room and scale * self.shrink_step >= self.smallest_scale:
            scale *= self.shrink_step
            layout = self.layout(scale=scale)
        left = (self.resolution.width - self.column_width) / 2
        top = max(highest, (self.resolution.stage_height - layout.height) / 2)
        frame = self.theme.blank_page(resolution=self.resolution)
        for setting, text in layout.blocks:
            frame = setting.written(
                frame=frame,
                text=text,
                at=ImagePoint(x=left, y=top),
                anchor=Anchor.LEFT_TOP,
            )
            top += self.block_height(setting=setting, text=text) + self.gap
        for label_text, text, row_height in zip(
            layout.labels, layout.texts, layout.row_heights
        ):
            frame = layout.row_label.written(
                frame=frame,
                text=label_text,
                at=ImagePoint(x=left, y=top),
                anchor=Anchor.LEFT_TOP,
            )
            frame = layout.row_text.written(
                frame=frame,
                text=text,
                at=ImagePoint(x=left + layout.label_width, y=top),
                anchor=Anchor.LEFT_TOP,
            )
            top += row_height + self.gap
        return frame

    def layout(self, *, scale: float) -> PyramidSlideLayout:
        """
        :param scale: How large the letters are, as a share of their own sizes.
        :return: The slide's text set at that scale and broken to fit the column.
        """

        def sized(size: int, face: FontFace) -> Typesetting:
            """
            :param size: The height of the letters at their own size.
            :param face: The face they are set in.
            :return: Text of that size at the scale, in the theme.
            """
            return self.theme.typesetting(size=round(size * scale), face=face)

        label = replace(sized(TextSize.LABEL, FontFace.BOLD), color=self.theme.muted)
        point = sized(TextSize.CLAIM, FontFace.BOLD)
        row_label = replace(
            sized(TextSize.BODY, FontFace.BOLD), color=self.theme.accent
        )
        row_text = sized(TextSize.BODY, FontFace.REGULAR)
        widest_label = min(
            max((row_label.text_width(text=row.label) for row in self.rows), default=0),
            self.column_width * self.widest_label_share,
        )
        label_width = widest_label + self.label_gap
        labels = tuple(
            row_label.wrapped(text=row.label, width=widest_label) for row in self.rows
        )
        texts = tuple(
            row_text.wrapped(text=row.text, width=self.column_width - label_width)
            for row in self.rows
        )
        blocks = tuple(
            (setting, setting.wrapped(text=text, width=self.column_width))
            for setting, text in ((label, self.label), (point, self.point))
            if text is not None
        )
        row_heights = tuple(
            max(
                self.block_height(setting=row_label, text=label_text),
                self.block_height(setting=row_text, text=text),
            )
            for label_text, text in zip(labels, texts)
        )
        height = (
            sum(
                self.block_height(setting=setting, text=text)
                for setting, text in blocks
            )
            + sum(row_heights)
            + self.gap * (len(blocks) + len(texts) - 1)
        )
        return PyramidSlideLayout(
            blocks=blocks,
            row_label=row_label,
            row_text=row_text,
            label_width=label_width,
            labels=labels,
            texts=texts,
            row_heights=row_heights,
            height=height,
        )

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

    theme: VideoTheme = PredefinedVideoTheme.NEUTRAL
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
        :return: The slide, in this look's size and theme, clear of the pyramid's
            map where it has one.
        """
        return PyramidPointSlide(
            rows=rows,
            point=point,
            label=label,
            resolution=self.resolution,
            theme=self.theme,
            clear_above=(
                0.0 if self.pyramid_map is None else self.pyramid_map.clear_below
            ),
        )
