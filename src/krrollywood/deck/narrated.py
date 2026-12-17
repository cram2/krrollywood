"""
A lecture deck as a narrated video: each slide a scene showing its page as the PDF draws
it, its speaker notes said over it, the videos on it playing in their place. A deck
becomes a narrated recording without being described a second time.
"""

from __future__ import annotations

import re
import tempfile
from dataclasses import dataclass, field, replace
from datetime import timedelta
from functools import cached_property
from pathlib import Path

import cv2
import numpy as np
import pypdfium2
from krrood_image.coordinates import ImageBox
from krrood_image.image import ColorImage

from krrollywood.deck.deck import Deck
from krrollywood.deck.elements import Video
from krrollywood.deck.geometry import Length
from krrollywood.deck.pdf import PDFRenderer
from krrollywood.deck.slides import Slide
from krrollywood.encoding import VideoFile
from krrollywood.frame import Resolution
from krrollywood.narration import NarratedLine, NarratedScene, Storyboard
from krrollywood.slides import HeldSlide

# %% a page as a scene


@dataclass(frozen=True, kw_only=True)
class PlayingVideo:
    """
    A video of a slide, played where its poster is on the page.
    """

    movie: VideoFile
    """
    What plays.
    """

    area: ImageBox[int]
    """
    Where on the frame it plays, in pixels: its poster's place.
    """

    @cached_property
    def _reading(self) -> _MovieReading:
        """
        The movie opened once, read frame after frame as the slide plays.
        """
        return _MovieReading(movie=self.movie)

    def drawn_on(self, *, frame: np.ndarray, moment: timedelta) -> None:
        """
        :param frame: The pixels of a frame, drawn into; the part of the movie outside
            it is left out.
        :param moment: A moment of the slide, from its start; past the movie's end, its
            last frame.
        """
        picture = cv2.resize(
            self._reading.frame_at(moment=moment),
            (self.area.right - self.area.left, self.area.bottom - self.area.top),
            interpolation=cv2.INTER_AREA,
        )
        top, left = max(self.area.top, 0), max(self.area.left, 0)
        bottom = min(self.area.bottom, frame.shape[0])
        right = min(self.area.right, frame.shape[1])
        if top >= bottom or left >= right:
            return
        frame[top:bottom, left:right] = picture[
            top - self.area.top : bottom - self.area.top,
            left - self.area.left : right - self.area.left,
        ]


@dataclass(kw_only=True)
class _MovieReading:
    """
    A movie kept open while it plays, so a frame costs a decode rather than an open
    and a seek.
    """

    movie: VideoFile
    """
    The movie read.
    """

    capture: cv2.VideoCapture | None = None
    """
    The movie opened, once the first frame is read.
    """

    frames_per_second: float = 0.0
    """
    How many frames one second of the movie holds.
    """

    last_index: int = 0
    """
    The index of the last frame of the movie.
    """

    next_index: int = -1
    """
    The index of the frame the capture reads next; -1 before it is opened.
    """

    last_frame: np.ndarray | None = None
    """
    The frame read last, as red, green and blue.
    """

    last_frame_index: int = -1
    """
    The index of :attr:`last_frame`.
    """

    def frame_at(self, *, moment: timedelta) -> np.ndarray:
        """
        :param moment: A moment from the movie's start; past its end, its last frame.
        :return: The frame there, as red, green and blue.
        """
        if self.capture is None:
            self.capture = cv2.VideoCapture(str(self.movie.path))
            self.frames_per_second = float(self.capture.get(cv2.CAP_PROP_FPS))
            self.last_index = int(self.capture.get(cv2.CAP_PROP_FRAME_COUNT)) - 1
            self.next_index = 0
        index = min(
            round(moment.total_seconds() * self.frames_per_second), self.last_index
        )
        if index == self.last_frame_index and self.last_frame is not None:
            return self.last_frame
        if index != self.next_index:
            self.capture.set(cv2.CAP_PROP_POS_FRAMES, index)
        read, frame = self.capture.read()
        if not read:
            return self.movie.frame_at(moment=moment).pixels
        self.next_index = index + 1
        self.last_frame_index = index
        self.last_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        return self.last_frame


@dataclass(kw_only=True)
class DeckPage(HeldSlide):
    """
    The page of a slide as a picture, with the videos on it playing in their place.
    """

    picture: ColorImage
    """
    The page, as large as the video's frame.
    """

    videos: tuple[PlayingVideo, ...] = ()
    """
    The videos on the page.
    """

    def frame_at(self, *, moment: timedelta) -> ColorImage:
        """
        :param moment: A moment of the slide, from its start.
        :return: The page, each of its videos showing its frame of that moment.
        """
        if not self.videos:
            return self.picture
        frame = self.picture.pixels.copy()
        for video in self.videos:
            video.drawn_on(frame=frame, moment=moment)
        return ColorImage(pixels=frame)


# %% the deck as scenes


@dataclass(kw_only=True)
class NarratedDeck:
    """
    A deck told as a video: every slide's page held while its speaker notes are said,
    one line per paragraph, without the to-do.
    """

    deck: Deck
    """
    The deck told.
    """

    resolution: Resolution = field(default_factory=Resolution.standard)
    """
    The size of the video's frames; a page is fitted above their subtitle band.
    """

    least_held_for: timedelta = timedelta(seconds=3)
    """
    How long a slide is held at the least: as long as this for a slide without notes,
    longer for one whose notes or videos take longer.
    """

    pause: timedelta = timedelta(seconds=0.5)
    """
    How long it is between two lines said over the same slide.
    """

    def storyboard(self) -> Storyboard:
        """
        :return: The slides in order, each with its notes said over it.
        """
        return Storyboard(scenes=self.scenes(), pause=self.pause)

    def scenes(self) -> list[NarratedScene]:
        """
        :return: One scene per slide: its page, held for its videos, with its lines.
        """
        scenes = []
        for page_number, (slide, picture) in enumerate(
            zip(self.deck.slides, self.pictures()), start=1
        ):
            videos = self.videos_on(slide=slide, page_number=page_number)
            held_for = max(
                (self.least_held_for, *(video.movie.duration for video in videos))
            )
            scenes.append(
                NarratedScene(
                    role_taker=DeckPage(
                        picture=picture, videos=videos, held_for=held_for
                    ),
                    lines=self.lines_of(slide=slide),
                )
            )
        return scenes

    @staticmethod
    def lines_of(*, slide: Slide) -> tuple[NarratedLine, ...]:
        """
        :param slide: A slide.
        :return: Its notes, without the to-do, one line per paragraph, a paragraph's
            line breaks and runs of spaces said as one space.
        """
        paragraphs = re.split(r"\n\s*\n", slide.notes)
        return tuple(
            NarratedLine(written=" ".join(paragraph.split()))
            for paragraph in paragraphs
            if paragraph.strip()
        )

    # %% where the page goes

    @property
    def pixels_per_inch(self) -> float:
        """
        How large the page is drawn: as large as fits the frame above its subtitle
        band.
        """
        page = self.deck.page_size
        return min(
            self.resolution.width / page.width,
            self.resolution.stage_height / page.height,
        )

    @property
    def page_area(self) -> ImageBox[int]:
        """
        Where on the frame the page is drawn: centred above the subtitle band.
        """
        page = self.deck.page_size
        width = round(page.width * self.pixels_per_inch)
        height = round(page.height * self.pixels_per_inch)
        return ImageBox.from_corner_and_size(
            left=(self.resolution.width - width) // 2,
            top=round((self.resolution.stage_height - height) / 2),
            width=width,
            height=height,
        )

    def pictures(self) -> list[ColorImage]:
        """
        :return: Every page as the PDF draws it, without its to-do note, on a frame of
            the deck's page colour.
        """
        area = self.page_area
        size = (area.right - area.left, area.bottom - area.top)
        pictures = []
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "deck.pdf"
            shown = replace(
                self.deck,
                slides=[replace(slide, todo="") for slide in self.deck.slides],
            )
            PDFRenderer(deck=shown, path=path).render()
            document = pypdfium2.PdfDocument(path)
            try:
                for page in document:
                    rendered = page.render(
                        scale=self.pixels_per_inch / Length(inches=1).points,
                        rev_byteorder=True,
                    ).to_numpy()
                    frame = ColorImage.uniform(
                        resolution=self.resolution, color=self.deck.theme.page
                    ).pixels.copy()
                    frame[area.top : area.bottom, area.left : area.right] = cv2.resize(
                        rendered[..., :3], size, interpolation=cv2.INTER_AREA
                    )
                    pictures.append(ColorImage(pixels=frame))
            finally:
                document.close()
        return pictures

    def videos_on(self, *, slide: Slide, page_number: int) -> tuple[PlayingVideo, ...]:
        """
        :param slide: A slide of the deck.
        :param page_number: Its number in the deck, from one.
        :return: The videos on its page, each where its poster is drawn.
        """
        area = self.page_area
        scale = self.pixels_per_inch
        videos = []
        for element in self.deck.page_elements(slide=slide, page_number=page_number):
            if not isinstance(element, Video):
                continue
            size = element.displayed_size()
            left = area.left + round(element.position.x * scale)
            top = area.top + round(element.position.y * scale)
            videos.append(
                PlayingVideo(
                    movie=VideoFile(path=element.movie),
                    area=ImageBox.from_corner_and_size(
                        left=left,
                        top=top,
                        width=max(round(size.width * scale), 1),
                        height=max(round(size.height * scale), 1),
                    ),
                )
            )
        return tuple(videos)
