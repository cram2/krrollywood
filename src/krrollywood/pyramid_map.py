"""
A map of a pyramid's structure drawn in a corner of every scene, so the audience sees
where in the argument the video stands: the governing thought at the top, the ideas
under it, and the evidence under those, lit by what the scene says and what was told
before it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
from enum import Enum

import cv2
from krrood_image.color import Color
from krrood_image.coordinates import (
    ImageBox,
    ImagePoint,
    ImageResolution,
    PixelLocation,
)
from krrood_image.image import ColorImage


from krrollywood.frame import Resolution
from krrollywood.pyramid import (
    EvidencedIdea,
    MintoPyramid,
    PyramidEvidence,
    SummarisingIdea,
)
from krrollywood.pyramid_storyboard import PresentedPart, PyramidFocus, PyramidStone
from krrollywood.slides import HeldSlide
from krrollywood.theme import PredefinedVideoTheme, VideoTheme
from krrollywood.video import Video

# %% the stones of the map


class StoneState(Enum):
    """
    How far the video has come with one stone of the pyramid.
    """

    AHEAD = "ahead"
    """
    Not said yet.
    """

    TOLD = "told"
    """
    Said by a scene before this one.
    """

    SAID = "said"
    """
    Said by this scene.
    """


@dataclass(frozen=True, kw_only=True)
class PyramidMapStone:
    """
    One stone of the pyramid as the map places it.
    """

    stone: PyramidStone
    """
    The idea or the piece of evidence it stands for.
    """

    level: int
    """
    How far below the governing thought it is: the governing thought is at level 0.
    """

    across: float
    """
    Where it is from left to right, in slots: each stone with nothing under it takes
    one slot, and a stone with stones under it stands over the middle of theirs.
    """

    above: PyramidStone | None
    """
    The stone it stands under; none for the governing thought.
    """

    @property
    def is_evidence(self) -> bool:
        """
        Whether it is a piece of evidence rather than an idea.
        """
        return isinstance(self.stone, PyramidEvidence)


@dataclass(frozen=True, kw_only=True)
class PyramidMapLayout:
    """
    Every stone of a pyramid, placed from the top down and left to right.
    """

    stones: tuple[PyramidMapStone, ...]
    """
    The stones, each before the stones under it.
    """

    @classmethod
    def laid_out(cls, *, pyramid: MintoPyramid) -> PyramidMapLayout:
        """
        :param pyramid: The message whose structure is placed.
        :return: Its stones: the ideas, and the evidence under the ideas at the bottom.
        """
        return cls(
            stones=cls.stones_from(
                stone=pyramid.governing_thought, level=0, above=None, first_slot=0
            )
        )

    @classmethod
    def stones_from(
        cls,
        *,
        stone: PyramidStone,
        level: int,
        above: PyramidStone | None,
        first_slot: int,
    ) -> tuple[PyramidMapStone, ...]:
        """
        :param stone: A stone of the pyramid.
        :param level: How far below the governing thought it is.
        :param above: The stone it stands under; none for the governing thought.
        :param first_slot: The first slot not taken by the stones left of it.
        :return: The stone, then every stone under it, placed from that slot on.
        """
        below = cls.supporting(stone=stone)
        if not below:
            return (
                PyramidMapStone(
                    stone=stone, level=level, across=float(first_slot), above=above
                ),
            )
        placed: list[PyramidMapStone] = []
        slot = first_slot
        for each in below:
            branch = cls.stones_from(
                stone=each, level=level + 1, above=stone, first_slot=slot
            )
            slot += sum(1 for one in branch if not cls.supporting(stone=one.stone))
            placed.extend(branch)
        tops = [one.across for one in placed if one.above is stone]
        return (
            PyramidMapStone(
                stone=stone, level=level, across=(tops[0] + tops[-1]) / 2, above=above
            ),
            *placed,
        )

    @staticmethod
    def supporting(*, stone: PyramidStone) -> tuple[PyramidStone, ...]:
        """
        :param stone: A stone of the pyramid.
        :return: The stones right under it: a point's grouping, an idea's evidence, or
            nothing under a piece of evidence or an idea without any.
        """
        if isinstance(stone, SummarisingIdea):
            return stone.support.ideas
        if isinstance(stone, EvidencedIdea):
            return stone.evidence
        return ()

    @property
    def slots(self) -> int:
        """
        How many slots wide the pyramid is: the stones with nothing under them.
        """
        return sum(1 for stone in self.stones if not self.supporting(stone=stone.stone))

    @property
    def levels(self) -> int:
        """
        How many levels deep the pyramid is, the governing thought's included.
        """
        return 1 + max(stone.level for stone in self.stones)

    def stone_of(self, *, stone: PyramidStone) -> PyramidMapStone:
        """
        :param stone: An idea or a piece of evidence of the pyramid.
        :return: Where that very stone is placed.
        """
        return next(each for each in self.stones if each.stone is stone)


# %% the map


@dataclass(kw_only=True)
class PyramidMap:
    """
    A pyramid's map in the top right corner: a dot per idea and a square per piece of
    evidence, joined to what they stand under. What the scene says is in the accent
    colour, its subject ringed; what was told is filled, and what is ahead hollow.
    """

    theme: VideoTheme = PredefinedVideoTheme.NEUTRAL
    """
    The colours the map is drawn in: the scenes'.
    """

    resolution: Resolution = field(default_factory=Resolution.standard)
    """
    The size of the frames it is drawn on.
    """

    width: int = 240
    """
    Pixels the panel is wide.
    """

    height: int = 104
    """
    Pixels the panel is high.
    """

    padding: int = 14
    """
    Pixels between the panel's edge and the stones nearest it.
    """

    largest_radius: float = 6.0
    """
    Pixels a dot reaches from its centre, where the stones have room for it; they are
    made smaller where a pyramid is wide.
    """

    ring_gap: float = 3.0
    """
    Pixels between the subject's dot and the ring around it.
    """

    @property
    def box(self) -> ImageBox[float]:
        """
        Where on the frame the panel is: the top right corner, a margin in from the
        right and half a margin down from the top. A scene leaves it clear.
        """
        return ImageBox.from_corner_and_size(
            left=self.resolution.width - self.resolution.margin - self.width,
            top=self.resolution.margin / 2,
            width=self.width,
            height=self.height,
        )

    @property
    def clear_below(self) -> float:
        """
        How far down a scene that keeps clear of the map may start drawing, in pixels
        from the top of the frame: half a margin below the panel.
        """
        return self.box.bottom + self.resolution.margin / 2

    def centre(
        self, *, stone: PyramidMapStone, layout: PyramidMapLayout
    ) -> ImagePoint[float]:
        """
        :param stone: A placed stone.
        :param layout: Every stone of its pyramid, placed.
        :return: Where its centre is on the panel, in pixels from the panel's top left
            corner.
        """
        inner_width = self.width - 2 * self.padding
        inner_height = self.height - 2 * self.padding
        level_height = inner_height / max(layout.levels - 1, 1)
        return ImagePoint(
            x=self.padding + (stone.across + 0.5) * inner_width / layout.slots,
            y=self.padding + stone.level * level_height,
        )

    def radius(self, *, layout: PyramidMapLayout) -> float:
        """
        :param layout: Every stone of a pyramid, placed.
        :return: Pixels a dot reaches from its centre: the largest, or less where the
            slots are too narrow for it.
        """
        slot_width = (self.width - 2 * self.padding) / layout.slots
        return min(self.largest_radius, slot_width * 0.32)

    def color_of(self, *, state: StoneState) -> Color:
        """
        :param state: How far the video has come with a stone.
        :return: What a stone, and the line up from it, are drawn in.
        """
        return {
            StoneState.AHEAD: self.theme.muted,
            StoneState.TOLD: self.theme.text,
            StoneState.SAID: self.theme.accent,
        }[state]

    def picture(
        self,
        *,
        layout: PyramidMapLayout,
        focus: PyramidFocus,
        told: tuple[PyramidStone, ...],
    ) -> ColorImage:
        """
        :param layout: Every stone of the pyramid, placed.
        :param focus: Where the scene stands in it.
        :param told: Every stone said by the scenes before it.
        :return: The panel, as big as :attr:`box`.
        """
        told_focus = PyramidFocus(said=told)

        def state_of(stone: PyramidStone) -> StoneState:
            """
            :param stone: A stone of the pyramid.
            :return: How far the video has come with it at this scene.
            """
            if focus.says(stone=stone):
                return StoneState.SAID
            if told_focus.says(stone=stone):
                return StoneState.TOLD
            return StoneState.AHEAD

        pixels = (
            ColorImage.uniform(
                resolution=ImageResolution(width=self.width, height=self.height),
                color=self.theme.panel,
            )
            .framed(
                around=ImageBox.from_corner_and_size(
                    left=0, top=0, width=self.width - 1, height=self.height - 1
                ),
                color=self.theme.hairline,
                thickness=1,
            )
            .pixels.copy()
        )
        radius = self.radius(layout=layout)
        order = (StoneState.AHEAD, StoneState.TOLD, StoneState.SAID)
        by_state = sorted(
            layout.stones, key=lambda stone: order.index(state_of(stone.stone))
        )
        for stone in by_state:
            if stone.above is None:
                continue
            above = layout.stone_of(stone=stone.above)
            state = min(
                state_of(stone.stone),
                state_of(above.stone),
                key=order.index,
            )
            cv2.line(
                pixels,
                self.pixel(point=self.centre(stone=above, layout=layout)),
                self.pixel(point=self.centre(stone=stone, layout=layout)),
                self.bytes_of(
                    color=self.theme.hairline
                    if state is StoneState.AHEAD
                    else self.color_of(state=state)
                ),
                1 if state is StoneState.AHEAD else 2,
                cv2.LINE_AA,
            )
        for stone in by_state:
            centre = self.centre(stone=stone, layout=layout)
            state = state_of(stone.stone)
            color = self.bytes_of(color=self.color_of(state=state))
            thickness = 1 if state is StoneState.AHEAD else cv2.FILLED
            if state is StoneState.AHEAD:
                cv2.circle(
                    pixels,
                    self.pixel(point=centre),
                    round(radius),
                    self.bytes_of(color=self.theme.panel),
                    cv2.FILLED,
                    cv2.LINE_AA,
                )
            if stone.is_evidence:
                half = radius * 0.8
                cv2.rectangle(
                    pixels,
                    self.pixel(point=ImagePoint(x=centre.x - half, y=centre.y - half)),
                    self.pixel(point=ImagePoint(x=centre.x + half, y=centre.y + half)),
                    color,
                    thickness,
                    cv2.LINE_AA,
                )
            else:
                cv2.circle(
                    pixels,
                    self.pixel(point=centre),
                    round(radius),
                    color,
                    thickness,
                    cv2.LINE_AA,
                )
            if focus.subject is stone.stone:
                cv2.circle(
                    pixels,
                    self.pixel(point=centre),
                    round(radius + self.ring_gap),
                    self.bytes_of(color=self.theme.accent),
                    1,
                    cv2.LINE_AA,
                )
        return ColorImage(pixels=pixels)

    def over(
        self,
        *,
        scene: Video,
        layout: PyramidMapLayout,
        focus: PyramidFocus,
        told: tuple[PyramidStone, ...],
    ) -> Video:
        """
        :param scene: A scene of the pyramid.
        :param layout: Every stone of the pyramid, placed.
        :param focus: Where the scene stands in it.
        :param told: Every stone said by the scenes before it.
        :return: The scene with the map drawn over its top right corner; a slide stays
            a slide the storyboard can hold longer.
        """
        picture = self.picture(layout=layout, focus=focus, told=told)
        if isinstance(scene, HeldSlide):
            return PyramidMappedSlide(
                slide=scene, picture=picture, box=self.box, held_for=scene.held_for
            )
        return PyramidMappedVideo(scene=scene, picture=picture, box=self.box)

    def scenes_over(
        self, *, pyramid: MintoPyramid, parts: list[PresentedPart[Video]]
    ) -> list[Video]:
        """
        :param pyramid: The message told.
        :param parts: Its parts as a look drew them, in the order they are told.
        :return: Each part's scene with the map over it, lit by what the scene says
            and by what the scenes before it said.
        """
        layout = PyramidMapLayout.laid_out(pyramid=pyramid)
        told: tuple[PyramidStone, ...] = ()
        scenes = []
        for part in parts:
            scenes.append(
                self.over(scene=part.drawn, layout=layout, focus=part.focus, told=told)
            )
            told = told + part.focus.said
        return scenes

    @staticmethod
    def pixel(*, point: ImagePoint[float]) -> tuple[int, int]:
        """
        :param point: A point on the panel.
        :return: The pixel nearest to it, as OpenCV takes it.
        """
        location = PixelLocation.nearest(point=point)
        return (location.column, location.row)

    @staticmethod
    def bytes_of(*, color: Color) -> tuple[int, ...]:
        """
        :param color: A colour.
        :return: Its red, green and blue bytes, as OpenCV takes them.
        """
        return tuple(int(channel) for channel in color.to_red_green_blue_bytes())


# %% scenes with the map drawn over them


@dataclass(kw_only=True)
class PyramidMappedVideo(Video):
    """
    A scene with a pyramid's map pasted over it.
    """

    scene: Video
    """
    The scene as its look drew it.
    """

    picture: ColorImage
    """
    The map, as the scene's place in the pyramid lights it.
    """

    box: ImageBox[float]
    """
    Where on the frame the map is pasted.
    """

    @property
    def duration(self) -> timedelta:
        """
        As long as the scene.
        """
        return self.scene.duration

    def frame_at(self, *, moment: timedelta) -> ColorImage:
        return self.scene.frame_at(moment=moment).pasted(
            picture=self.picture, into=self.box
        )


@dataclass(kw_only=True)
class PyramidMappedSlide(HeldSlide):
    """
    A slide with a pyramid's map pasted over it, held as long as the storyboard holds
    it.
    """

    slide: HeldSlide
    """
    The slide as its look or its author drew it, the same at every moment.
    """

    picture: ColorImage
    """
    The map, as the slide's place in the pyramid lights it.
    """

    box: ImageBox[float]
    """
    Where on the frame the map is pasted.
    """

    def frame_at(self, *, moment: timedelta) -> ColorImage:
        """
        :param moment: A moment of the slide, from its start.
        :return: The slide's frame, which is the same at every moment, with the map
            over it.
        """
        return self.slide.frame_at(moment=timedelta(0)).pasted(
            picture=self.picture, into=self.box
        )
