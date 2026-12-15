---
name: pyramid-video
description: Build a narrated video's message as a Minto pyramid by chatting with its author, check the principle's rules as it grows, then write the one Python file that makes the video with krrollywood. Invoke as "/krrollywood:pyramid-video [what the video is about]". Use when someone wants to plan, outline or make an explainer, results or decision video with krrollywood, or to structure a message by the Pyramid Principle.
---

# A video built as Minto's pyramid

You build the video's message with its author, one level at a time, then write one
Python file that turns it into a video with krrollywood. The author decides what is
said and how it looks; you ask, propose wording, and hold the message to the rules.

Read [`pyramid-rules.md`](pyramid-rules.md) before the first question. It holds what each
part of the pyramid is and the rules you check. [`example_video.py`](example_video.py)
is the shape of the file you write.

## How to talk

- Ask one part at a time, and give the author your draft of it to correct: most authors
  know what they want to say but not how the principle phrases it.
- After each part, say back what you have, then check it against the rules for that
  part. Name a broken rule and propose a fix; never fix it silently.
- Rules marked *the package's* make krrollywood raise: the file cannot be written while
  one is broken. Rules marked *the author's* are judgments: put the question, and accept
  the author's answer.
- Keep a running outline of the pyramid in the conversation, indented by level, so the
  author always sees the whole.

## 1. The audience

Ask who watches the video, what they already know, and what they are to think or do
afterwards. Everything below is judged against this: the situation is what *they* know,
the question is the one *they* would ask. Ask how long the video may be; about one line
of narration takes five seconds.

## 2. The introduction

Draft and agree, in this order:

1. **Situation**: what the audience already knows and agrees with.
2. **Complication**: what changed in that situation.
3. **Question**: the one question the complication raises in the audience's mind.

## 3. The governing thought

The answer to the question, as one sentence that says something. Agree on it before
anything under it: every idea below exists to support it.

## 4. The key line, then each grouping

The governing thought raises a question in the audience (often "Why?" or "How?"). The
ideas that answer it are the key line. For it and for each grouping below, settle:

1. The **question** the idea above raises.
2. Whether the grouping is **inductive** (ideas of one kind side by side: its `kind`, a
   plural noun, and its order, by time, structure or degree) or **deductive** (a chain
   whose last idea follows from the ones before).
3. The **ideas**, each a sentence that says something.

Then, for each idea, ask whether it needs ideas under it (it becomes a summarising idea,
and you repeat this step for it) or whether evidence bears it out (it is an evidenced
idea, step 5). Work down one branch at a time, top down and left to right, in the order
the video tells it.

## 5. The evidence

For each idea at the bottom, ask what bears it out. Some ideas need no showing; that is
fine, they are said with their grouping. Evidence is either

- a **fact**, said and written on screen with its source (`PyramidEvidence`), or
- an **exhibit**: something the author shows, with its fact said over it
  (`PyramidExhibit`). It is a video the author makes:
  - a table, `slides.TabularDataSlide`;
  - footage, `encoding.VideoFile` of a recording, or a stretch of it with
    `footage.ViewOfTheRun` and `footage_playback.FootagePlayback`;
  - a picture, `slides.SingleFrameSlide`.

  Footage keeps its own length, so it must last at least as long as its fact is said.

## 6. Check the whole

Show the whole outline. Go through every rule in `pyramid-rules.md` once more, over the
whole pyramid. Pay most attention to the rules that span levels: does each point sum up
its grouping, and is any idea in two places?

## 7. The look

Ask which look the video takes. Never pick one for the author:

- **Still slides**: `pyramid_slides.PyramidSlideLook`. Each scene is a point over
  labelled rows. It needs nothing beyond krrollywood.
- **Animated scenes**: `pyramid_paintings.ManimPyramidLook`. Each scene reveals a card
  with each line. It needs the `animation` extra, and cairo and pango on the machine.

Then ask for the theme (`theme.VideoTheme.neutral()`, dark on white, or
`theme.VideoTheme.dark()`), and whether subtitles are burned in (the default) or a track
the viewer can switch off (`production.Subtitling.SOFT`). Labels in another language
than English are a `pyramid_storyboard.PyramidWording`.

## 8. Write the file

Ask where the file goes, and its name. Write it in the shape of `example_video.py`:

- A docstring that says what the video tells, and how to run it.
- `AUDIENCE`, as agreed in step 1.
- One constant per exhibit, built before the pyramid. Use paths the author gives you.
  Leave a `TODO` the author can see for anything they still have to make.
- `pyramid()`, which builds the whole `pyramid.MintoPyramid`, nested as agreed.
- `production(*, voice)`, which builds the look, then
  `pyramid_storyboard.PyramidNarrative(pyramid=..., look=...).storyboard()`, then the
  `production.VideoProduction`.
- `if __name__ == "__main__":`, which writes the video next to the file.

For the animated look, `production` builds the look with the same voice it gives the
production, because each scene is paced by its own lines:

```python
from krrollywood.pyramid_paintings import ManimPyramidLook

look = ManimPyramidLook(voice=voice, theme=THEME)
```

Pass every argument by keyword, as krrollywood does. Nothing about this video goes into
the krrollywood package: everything it needs is in this one file.

Then check the file imports and builds the pyramid:

```bash
python -c "import runpy; runpy.run_path('<file>', run_name='check')['pyramid']()"
```

This catches a grouping of fewer than two ideas (`TooFewSupportingIdeas`) and an idea
placed twice with the same evidence or grouping (`IdeaInTwoPlaces`). A statement said in
two places with other evidence passes it: step 6 is where you catch that. Then tell the
author how to make the video: `python <file>` needs the narrator (`pip install krrollywood[narrator]` and the Kokoro
model files, as krrollywood's README says). Making a video takes minutes, so run it only
when they ask.
