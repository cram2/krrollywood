# krrollywood: narrated, subtitled videos

`krrollywood` makes narrated, subtitled mp4 videos out of scenes you write: the
results of an experiment, a demonstration of a robot, a walk through a piece of code, an
explainer of an idea. A
video is a `Storyboard`: scenes in order, each with the lines of narration that start
with it. `VideoProduction` then:

- holds each slide long enough for its lines to be said,
- lays the scenes on a timeline, dissolving each into the next,
- has the narrator say the lines,
- burns the subtitles into the picture, or adds them as a track the viewer can switch
  off,
- encodes the picture as H.264 to a byte budget,
- and joins the narration to it as AAC.

It also renders lecture decks to .pptx and .pdf: see [Lecture decks](#lecture-decks).

## A minimal video

```python
from datetime import timedelta
from pathlib import Path

from krrollywood.narration import NarratedLine, NarratedScene, Storyboard
from krrollywood.production import VideoProduction
from krrollywood.slides import TabularDataRow, TabularDataSlide, TextCard
from krrollywood.timeline import Transition

storyboard = Storyboard(
    [
        NarratedScene(
            role_taker=TextCard(
                "Pouring in simulation", "12 runs", held_for=timedelta(seconds=2)
            ),
            lines=(NarratedLine("The robot pours into a cup twelve times."),),
        ),
        NarratedScene(
            role_taker=TabularDataSlide(
                "Results", (TabularDataRow("Poured without spilling", "11 of 12"),)
            ),
            lines=(NarratedLine("It spilled once."),),
            transition=Transition.CUT,
        ),
    ]
)
VideoProduction(storyboard).written_to(Path("pouring.mp4"))
```

`test/test_production.py` makes a video just like this one, with
a test voice in place of the speech model.

## Videos and scenes

Everything that plays is a `video.Video`: it has a `duration` and a `frame_at(moment)`,
both in `timedelta`s. A slide, footage, a timeline and a video file on disk
(`encoding.VideoFile`) are all videos. A new kind of picture is a subclass of
`video.Video`; a slide subclasses `slides.HeldSlide` instead, which lasts as long as it is
held (`held_for`), and the storyboard holds it longer when its lines need the time. A
video whose length comes from what it shows, such as footage, keeps that length, and a
line that would still be being said when the next begins is refused with
`NarrationOverrun`.

A `timeline.TimelineScene` is the part a video plays in a timeline: `TimelineScene(role_taker=video)`.
Any video can be a scene, a whole timeline included, so a chapter can be one scene of a
longer video. Each scene says how the scene before passes into it (`transition`):
`Transition.DISSOLVE` by default, or `Transition.CUT`, for example where the two would
write different text in one place. `narration.NarratedScene` is a scene with the lines
that start with it.

Videos that come with the package:

- `slides.SingleFrameSlide`: one picture held.
- `slides.TextCard`: a heading and a line. Use it as a title card or an end card.
- `slides.TabularDataSlide`: a table of named rows and their values, such as results.
- `slides.FormulaSlide`: a formula typeset with LaTeX, centred on the page; see
  [Formulas](#formulas).
- `footage_playback.FootagePlayback`: a stretch of a recording filling the frame, sped
  up with the speed shown on a badge, and optionally a second view of the same stretch
  in the corner.
- `footage_playback.TitleOverFootage`: a title over footage, fading out.

`footage.ViewOfTheRun` is a stretch of any video, for example an `encoding.VideoFile` of
what `semantic_digital_twin.adapters.mujoco_video_recording` records of a simulated run.
`footage.Framing` cuts margins off its pictures.

A frame is a `ColorImage` of `krrood_image`, the pixels of one picture, which pastes and
fits pictures and draws outlines, lines and arrows. Colours are its `Color`, positions
`ImagePoint` and rectangles `ImageBox`, in pixels from the top left corner
(`ImageBox.from_corner_and_size` makes a box from its left, top, width and height).
`typesetting.Typesetting` writes text, with the three letter sizes in
`typesetting.TextSize`, and `code.CodeTypesetting` writes a line of Python coloured as
an editor would. `Resolution.standard()` is 1280 × 720. Every scene leaves the bottom
band of the frame clear for the subtitles (`Resolution.stage_height`).

## Animated scenes

A scene can also be drawn by Manim rather than built frame by frame, for an explainer
that writes text on, grows bars or changes one shape into another.
`animation.AnimatedScene` is such a scene: a video like any other, paced by the lines
said over it.

Its beats are its lines, one beat per `NarratedLine`. A beat lasts as long as its line
plus the storyboard's pause, measured through the voice, so nothing has to be timed by
hand. Each step of a beat asks for a `length`; the steps are scaled down together where
they ask for more than the beat has, never stretched to fill it, and whatever time is
left is waited out. A scene that plays a different number of beats than it has lines
raises `BeatMiscount`.

`manim_drawing` draws with Manim, and its names say so. What a scene draws is a
`ManimScenePainting`: it answers `beats` with the `ManimAnimationStep`s to play on each
beat. Everything is drawn in a `VideoTheme`'s colours and fonts, so animated scenes and
slides look like one video; colours are `Color`s, and positions `ManimScenePoint`s in
Manim's units. The pieces a scene draws are builders, each a dataclass naming what it
shows: `ManimHeadline`, `ManimChip`, `ManimCard`, `ManimBoxNode`, `ManimArrowBetween`,
`ManimTickMark`, `ManimCrossMark`, `ManimGlow`, `ManimBarChart`,
`ManimHorizontalBarChart`, `ManimWaffleChart`, `ManimIconRow`, `ManimRunningCount`,
`ManimDriftingConstellation`, `ManimCodePanel` and `ManimChapterHeader`.
`manim_paintings` holds scenes to start from: `ManimTitleCard`, `ManimNumberedCards`,
`ManimOverviewCards` and `ManimClosingCards`.

`ManimRenderer` draws a scene once, to a lossless clip read back as frames and kept in a
`SceneCache` keyed by the painting and the lengths of its beats, so the picture is
compressed only once, where the video is encoded. An animated scene draws no captions
and no progress bar; the production draws both over every scene.

```python
from datetime import timedelta
from pathlib import Path

from krrollywood.animation import AnimatedScene
from krrollywood.manim_drawing import ManimRenderer
from krrollywood.narration import NarratedLine, NarratedScene, Storyboard
from krrollywood.overlays import ProgressBar
from krrollywood.manim_paintings import ManimTitleCard
from krrollywood.production import VideoProduction
from krrollywood.speech import KokoroTextToSpeech
from krrollywood.theme import PredefinedVideoTheme
from krrollywood.timeline import TimelineStyle

voice = KokoroTextToSpeech()
pause = timedelta(seconds=0.5)
lines = (NarratedLine(written="The robot pours into a cup twelve times."),)
opening = AnimatedScene(
    renderer=ManimRenderer(
        painting=ManimTitleCard(heading="Pouring in simulation", standfirst="12 runs"),
        theme=PredefinedVideoTheme.DARK,
    ),
    lines=lines,
    voice=voice,
    pause=pause,
)
VideoProduction(
    storyboard=Storyboard(
        scenes=[NarratedScene(role_taker=opening, lines=lines)], pause=pause
    ),
    voice=voice,
    timeline_style=TimelineStyle(overlays=[ProgressBar(theme=PredefinedVideoTheme.DARK)]),
).written_to(path=Path("pouring.mp4"))
```

Manim is in its own extra, since it needs cairo and pango on the machine
(`pip install krrollywood[animation]`, and `apt install libcairo2-dev libpango1.0-dev`
on Debian or Ubuntu). A scene draws a formula with `manim_drawing.ManimFormula`, which
typesets it as [Formulas](#formulas) says, rather than with Manim's own `MathTex`, and
sets it at the height `MathTex` would. Where Manim is not installed, the tests that draw
with it are left out and the tests of the beats still run.

## The look

A `theme.VideoTheme` holds the colours and fonts the slides and captions are drawn
in: the page, text, muted, hairline, panel, marker, accent and alert colours, how code is
coloured, and a `lettering.Typeface` (`PredefinedTypeface.DEJAVU` by default, since
matplotlib ships it; see [Fonts](#fonts)). Slides
take one as `theme=`. The colours are those of a `theme.Theme`, which a lecture deck's
`DeckTheme` has too. `theme.PredefinedVideoTheme` lists ready themes: `NEUTRAL`, dark
text on white, is the default; `DARK` is light text on a near-black page; `UNI_BREMEN`
is the look of the [lecture decks](#lecture-decks), in their Liberation fonts, so a
video can match a lecture. Each member is a `VideoTheme`, so pass it as it is:
`theme=PredefinedVideoTheme.DARK`. Footage keeps white text and dark badges whatever
the theme.

Burned-in subtitles are drawn in the band every scene keeps clear
(`captions.BandCaption`, given the video's theme), or in white on a shaded box over
the bottom of the picture (`captions.BoxedCaption`); pass the style to
`VideoProduction(captions=...)`. What a caption is read on over a picture is a
`shading.Shade`, given as `shade=`: an `EvenShade`, its corners rounded by
`corner_radius`, or a `GradientShade` that deepens from its top edge.

The frame rate, the dissolve between scenes and what is drawn over every frame are a
`timeline.TimelineStyle`, passed as `VideoProduction(timeline_style=...)`. Anything
drawn over the whole video rather than one scene is a `timeline.Overlay`, passed as
`TimelineStyle(overlays=[...])`. `overlays.ProgressBar(theme=...)` is a thin
bar along the top that fills in the accent colour as the video plays, across every
scene.

## Fonts

Videos and decks set text in a `lettering.Typeface`: a `Font` for each `FontRole`, the
sans-serif text, code (`MONOSPACE`) and symbols. A font is a `FontFamily`, whose files
draw it in pictures and PDFs, and the `installed_name` a .pptx names for it.
`PredefinedTypeface.DEJAVU` sets everything in DejaVu, which matplotlib ships; videos
take it by default. `PredefinedTypeface.LIBERATION` sets text in Liberation Sans and
Mono, and symbols in DejaVu Sans; lecture decks take it by default.

`lettering.FontFiles` finds the files by name, in the first directory that holds them:
those the environment variable `KRROLLYWOOD_FONTS` lists
(`environment.EnvironmentVariable.FONT_DIRECTORIES`, separated by `:` on Linux), then
the directories of `lettering.FontDirectory`: matplotlib's fonts, then
`/usr/share/fonts/truetype/liberation` and `/usr/share/fonts/truetype/dejavu`. A missing file raises `exceptions.MissingFontFile`.
Manim's animated scenes find fonts by family name instead, as installed.

## Formulas

`formulas.FormulaTypesetter` typesets a formula, given as LaTeX math without dollar
signs, the way Manim does it: `latex` compiles it to DVI, `dvisvgm` turns that into an
SVG of outlines and `dvipng` into a PNG with a transparent background. Video slides
(`slides.FormulaSlide`), Manim scenes (`manim_drawing.ManimFormula`) and lecture decks
(`deck.elements.Formula`) all typeset theirs with it, in the theme's text colour unless
given one. It needs a TeX installation
(`apt install texlive texlive-latex-extra dvisvgm dvipng`); without one, typesetting
raises `exceptions.MissingLatexTool`, and LaTeX that does not compile raises
`exceptions.FormulaTypesettingFailure`. The tests that typeset are skipped where LaTeX
is missing.

Typeset formulas are kept in `formulas` under the cache of [Keeping slow
parts](#keeping-slow-parts), keyed by a hash of their source, colour and resolution.

## Keeping slow parts

Slow parts of a scene, such as decoded recordings or rendered pictures, can be stored
with `cache.SceneCache`. It keeps them in the directory the environment variable
`KRROLLYWOOD_CACHE` names (`environment.EnvironmentVariable.CACHE_ROOT`), or in
`~/.cache/krrollywood` by default, so a second render does not recompute them.

## The narrator

By default the lines are spoken by the Kokoro speech model, run locally. Install it
with the `narrator` extra (`pip install krrollywood[narrator]`). Then download
`kokoro-v1.0.onnx` and `voices-v1.0.bin` from the
[kokoro-onnx model release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0)
into the `voice` folder of the cache. `KokoroTextToSpeech(voice=..., speed=...)` picks the
voice and its pace. Each line is trimmed of the silence around it, keeping a short
breath, and levelled to one loudness. Every line it says is kept in the cache, so
re-rendering a video reuses the same speech.

Any subclass of `speech.TextToSpeech`, which says a line with `speaks(text, pace) -> SoundChannel`,
can narrate instead. A storyboard with no lines makes a silent video, and then no
speech model is needed.

`NarratedLine(written=..., spoken=...)` is subtitled as written and said as spoken, for when the
two differ (for example numbers). `NarratedLine(..., pace=0.9)` says a line slower than the
voice's own speed, for one the viewer needs time to follow. To time steps of a scene
to the narration, measure the lines with `NarratedLine.start_times`. `Narration.report()` prints when each line
starts and how much silence follows it.

## Pyramids

`pyramid` holds a message built by the Minto Pyramid Principle, for a video's own file to
build and turn into scenes; it draws nothing itself. A `MintoPyramid` is a
`PyramidIntroduction` (`situation`, `complication`, `question`) and its
`governing_thought`, the answer to that question. Every `SummarisingIdea` sums up the
`IdeaGrouping` under it (`support`), which answers the `question` the idea raises; the
grouping under the governing thought is the `key_line`. A grouping is either

- a `DeductiveGrouping`, a chain whose last idea (`conclusion`) follows from the ones
  before (`premises`), or
- an `InductiveGrouping`, ideas of one `kind` (a plural noun, such as "reasons") in an
  `InductiveOrder`: `TIME`, `STRUCTURE` or `DEGREE`.

An `EvidencedIdea` sits at the bottom and carries the `PyramidEvidence` a scene can show.
`reading_order` gives every idea from the top down and left to right, and
`evidenced_ideas` the bottom ones alone. A grouping of fewer than two ideas raises
`TooFewSupportingIdeas`, and an idea placed twice `IdeaInTwoPlaces`; whether a grouping
leaves nothing out and repeats nothing (MECE) stays the author's judgment.

### A pyramid made into a video

`pyramid_storyboard.PyramidNarrative(pyramid=..., look=...).storyboard()` tells a
pyramid from the top down. These are its scenes, each with one line said per idea or fact:

1. The introduction: the situation, the complication and the question.
2. The answer: the governing thought, then each idea of the key line.
3. Every summarising idea, in reading order: the idea, then each idea of its grouping.
4. Every evidenced idea that has evidence: the idea and its stated facts, then one
   scene per `PyramidExhibit`.
5. A recap: the key line, then the governing thought.

A `PyramidExhibit` is evidence shown as a video the author made: footage, a
`TabularDataSlide` or code, with its fact said over it. It is compared by its fact
alone. A slide exhibit is held as long as its fact needs. Footage keeps its own length,
like any video: the author makes it long enough for the fact, or the production raises
`NarrationOverrun`. An evidenced idea without evidence was already said with its grouping, so it
gets no scene of its own.

The look is the author's choice, a `PyramidLook`:

- `pyramid_slides.PyramidSlideLook` draws still slides: a point over labelled rows,
  held while their lines are said.
- `pyramid_paintings.ManimPyramidLook(voice=...)` (the `animation` extra) draws animated
  scenes that reveal a card with each line. It is given the production's voice, to pace
  its beats. Each scene holds its last frame for `held_after`, so its last line ends
  before the next scene dissolves in. That must be at least the storyboard's `lead` and
  the timeline's `dissolve` together.

Either look can show where in the argument the video stands: give it a
`pyramid_map.PyramidMap` as `pyramid_map=`, in the look's theme
(`PyramidSlideLook(theme=THEME, pyramid_map=PyramidMap(theme=THEME))`). Every scene
then has a small map of the whole pyramid in its top right corner. Each idea is a dot
and each piece of evidence a square, joined to what it stands under. What the scene
says is lit in the accent colour, and the point or exhibit it is about is ringed.
What earlier scenes told is filled, and what is still ahead is hollow. Each part
knows where it stands as a `pyramid_storyboard.PyramidFocus`. The look's own scenes
keep clear of the map. It is drawn over the author's exhibits too, so an exhibit
should leave that corner free. A slide stays a slide under the map, so the
storyboard still holds it as long as its lines need.

The look's `pause` is the storyboard's. The labels a look writes (Situation, So, In
short, ...) are a `PyramidWording`, which a video in another language replaces.

```python
from pathlib import Path

from krrollywood.production import VideoProduction
from krrollywood.pyramid_slides import PyramidSlideLook
from krrollywood.pyramid_storyboard import PyramidNarrative

storyboard = PyramidNarrative(pyramid=pyramid, look=PyramidSlideLook()).storyboard()
VideoProduction(storyboard=storyboard).written_to(path=Path("pyramid.mp4"))
```

`test/test_pyramid_storyboard.py` makes a video of a small pyramid this way, and
`test/manim_drawing/test_pyramid_paintings.py` makes one in the animated look.

### A pyramid as a lecture deck

A pyramid can also be a lecture deck (the `deck` extra). `deck.pyramid.PyramidDeckLook`
draws the same parts in the same order as a video's scenes, one slide each. What a
video says over a part is that slide's speaker notes, one paragraph per line. Each slide
is titled with the question its point answers, such as *Why?*. The introduction,
evidence and the recap are titled with the wording's labels. The footer's sections are
the introduction, the answer and the recap. An exhibit becomes a picture of the middle
frame of its video, kept in the cache.

```python
from pathlib import Path

from krrollywood.deck.pdf import PDFRenderer
from krrollywood.deck.power_point import PowerPointRenderer
from krrollywood.deck.pyramid import PyramidDeckLook

deck = PyramidDeckLook().deck(pyramid=pyramid, title="Pouring", author="Your Name")
PowerPointRenderer(deck=deck, path=Path("pyramid.pptx")).render()
PDFRenderer(deck=deck, path=Path("pyramid.pdf")).render()
```

Pass `opening=[...]` to put slides such as a `TitleSlide` before the pyramid's.

A video's look and a deck's look are both a `PyramidPresentation`, which walks the
pyramid once for both. A new kind of output subclasses it and draws each part.

### A pyramid built by chatting with Claude

The repository is also a Claude Code plugin marketplace. Its plugin, `krrollywood`, has
the skill `pyramid-video`. The skill builds a pyramid with you in conversation, in this
order:

1. Who the audience is.
2. The situation, the complication and the question.
3. The governing thought, then the key line.
4. Each grouping, down to its evidence.

It checks the principle's rules as the pyramid grows. It asks whether you want a video, a
lecture deck or both, and which look the video takes. Then it writes the one Python file
that makes them. Install it in the project where
your video lives:

```
/plugin marketplace add cram2/krrollywood
/plugin install krrollywood@krrollywood
```

Then start it with `/krrollywood:pyramid-video`, or ask Claude to plan a video as a
pyramid. The skill is in `claude-plugin/skills/pyramid-video`. Its `example_video.py`
is the shape of the file it writes for a video, and `test/test_claude_plugin.py` makes a
video of it. Its `example_deck.py` is the shape of the file for a deck: a pyramid that
explains the Minto pyramid itself. `test/deck/test_pyramid.py` renders that deck.

Like krrood's other skills, the skill is code. `PyramidVideoSkill` in `agent_skills.py`
subclasses krrood's `Skill`, and each step of the conversation is a `Section` of rules.
These rules name the package's classes as `CodeReference`s, so a renamed class breaks the
skill rather than leaving it stale. `krrood skills` writes its `SKILL.md`, and
`krrood skills --check`, which the tests workflow runs on every pull request, fails when that file was edited by hand or not
regenerated.

## Lecture decks

`krrollywood.deck` describes a lecture deck once in Python and renders it to both
**.pptx** and **.pdf** in the Uni Bremen beamer look (16:9). Install it with the `deck`
extra (`pip install krrollywood[deck]`).

The PDF is written in Liberation Sans and Mono (`apt install fonts-liberation`) and in
the DejaVu Sans matplotlib ships; the .pptx names Arial, Courier New and Cambria Math,
which they stand in for. These are the deck theme's `lettering.PredefinedTypeface.LIBERATION`;
see [Fonts](#fonts) for where the files are found.

Formulas (`Formula`) are typeset as [Formulas](#formulas) says: the PDF draws the SVG
as vectors, and the .pptx shows the PNG.

`python -m krrollywood.deck.example` writes `example.pptx` and `example.pdf` into the
current directory. Copy `src/krrollywood/deck/example.py` to start a new deck:

```python
from pathlib import Path

from krrollywood.deck.deck import Deck
from krrollywood.deck.elements import Paragraph
from krrollywood.deck.pdf import PDFRenderer
from krrollywood.deck.power_point import PowerPointRenderer
from krrollywood.deck.slides import BulletSlide

deck = Deck(
    title="My lecture",
    author="Me",
    sections=["Introduction"],
    slides=[
        BulletSlide(
            title="Hello",
            section="Introduction",
            paragraphs=Paragraph.bullet_points(texts=["one", "{b:two}"]),
            take_away="that is all",
        )
    ],
)
PowerPointRenderer(deck=deck, path=Path("deck.pptx")).render()
PDFRenderer(deck=deck, path=Path("deck.pdf")).render()
```

| Module | Content |
|---|---|
| `elements` | `Paragraph`, `TextFrame`, `Picture`, `Video`, `Formula`, `Box`, `Arrow`, `Table` |
| `components` | `DiagramNode`, `Label`, `Caption`, `TakeAway`, `CodeBlock`, `Matrix`, `TodoNote` |
| `slides` | `TitleSlide`, `TableOfContentsSlide`, `SectionDividerSlide`, `BulletSlide`, `ComparisonSlide`, `ContentSlide`, `PlainSlide` |
| `deck` | `Deck` and `PageDecoration` (title bar, footer navigation, logo) |
| `pyramid` | `PyramidDeckLook`, `PyramidPointSlide`, `PyramidExhibitSlide`: a Minto pyramid as a deck |
| `narrated` | `NarratedDeck`, `DeckPage`, `PlayingVideo`, `MovieReading`: a deck as a narrated video |
| `style` | `DeckTheme`, `PredefinedDeckTheme`, `BulletLevel`, `Alignment`, `VerticalAnchor`, `Rotation` |
| `markup` | the inline markup below |
| `geometry` | `Position`, `Size`, `Rectangle`, `Length` |
| `power_point`, `pdf` | the renderers |
| `assets` | logos, robot sketch, example code |

Inside any string, not nested: `{b:bold}` `{i:italic}` `{a:alert red}`
`{s:structure blue bold}` `{m:monospace}` `{y:math symbol font}` `{t:todo marker}`.

A deck draws in a `style.DeckTheme`, `Deck.theme`, by default
`PredefinedDeckTheme.UNI_BREMEN`; `PredefinedDeckTheme.NEUTRAL` and `DARK` are ready
too. Each shares its colours with the `PredefinedVideoTheme` of its name, and every one
is set in Liberation, so the .pptx names Arial and Courier New. It has the colours of every `theme.Theme`, which
a video's theme has too, and the few only a deck draws (the title slide's band, faded
contents entries, the divider heading, to-do notes, diagram lines and labels). What the deck
lays out itself (the title bar and footer, the title slide, the table of contents,
section dividers, take-aways, code blocks, to-do notes and markup spans) is coloured from
that theme. Colours are `krrood_image.color.Color` values. An element you make yourself,
such as a `Paragraph` or a `Box`, has no deck yet, so it defaults to the Uni Bremen
colours: in another theme, give it the theme's, as in
`Paragraph(text=..., color=theme.text)`. A deck theme's `typeface` gives its fonts, by
default Liberation.

- A page is 13.333 × 7.5 in; every coordinate is in inches from the top left.
- The title bar is at the top and the footer (page number, section navigation, logo)
  below y = 6.97, so content goes between y ≈ 1.2 and 6.8.
- `Deck.sections` lists the footer's sections; each slide's `section` highlights one.
- Bullets: `BulletLevel.FIRST` a ▶ in the accent colour, `SECOND` –, `THIRD` •.
- `TitleSlide` and `PlainSlide` have no title bar and no footer.
- A slide's `todo` shows as a sticky note on it and leads its speaker notes.

### A deck as a narrated video

`deck.narrated.NarratedDeck` turns a deck into a narrated video, without describing it a
second time. Each slide becomes a held scene that shows its page as the PDF draws it,
rasterised with pypdfium2. The page is fitted above the subtitle band, on the deck
theme's page colour.

- Each paragraph of a slide's `notes` is one line said over the page. The `todo` is
  left out.
- A slide without notes is held in silence for `least_held_for`.
- A `Video` on a slide plays its movie where its poster is. The slide is held at least
  until the movie ends.

A deck made by a `PyramidDeckLook` says the same lines over the same parts as the
pyramid's own video.

```python
from pathlib import Path

from krrollywood.deck.narrated import NarratedDeck
from krrollywood.production import VideoProduction

storyboard = NarratedDeck(deck=deck).storyboard()
VideoProduction(storyboard=storyboard).written_to(path=Path("lecture.mp4"))
```

## Size

Sizes are `krrood.units.DataSize` and bit rates `krrood.units.BitRate` (`DataSize.from_bytes(count=40_000)`,
`BitRate(amount_per_second=DataSize(magnitude=64_000))` for 64 kilobits a second). The file may take
`VideoProduction.picture_bit_rate` over its length; for a video that must fit another
size, such as a venue's, subclass `VideoProduction` and override `size_allowed_for`.
`encoder=H264Encoder(preset=EncoderPreset.FAST)` encodes a quick draft.
