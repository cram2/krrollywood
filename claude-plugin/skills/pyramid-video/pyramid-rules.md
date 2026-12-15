# The pyramid's parts and the rules they keep

Each rule says whose it is:

- *The package's*: krrollywood raises when it is broken.
- *The author's*: a judgment. Ask the author, and accept the answer.

## The introduction: `pyramid.PyramidIntroduction`

- `situation`: what the audience already knows and agrees with.
  - *The author's*: it tells the audience nothing new and nothing they would dispute.
    Something they would dispute is a complication.
- `complication`: what happened in that situation that raises a question.
  - *The author's*: it is a change, a problem or something new, not the answer.
- `question`: the question the complication raises, which the governing thought
  answers.
  - *The author's*: it is the one the audience would ask, and there is only one.

## The governing thought: `pyramid.SummarisingIdea`

The top of the pyramid, the answer to the introduction's question.

- *The author's*: it answers the question exactly as asked.
- *The author's*: it says something. "There are three issues" announces a list;
  "Fix the pump first" says something.

## A grouping: `pyramid.IdeaGrouping`

The ideas under a point, which answer the `question` the point raises.

- *The package's*: a grouping has at least two ideas (`TooFewSupportingIdeas`). A point
  with one idea under it is that idea, said twice.
- *The author's*: a grouping holds no more than about five ideas. More are hard to
  follow; group them under points of their own.
- *The author's*: the ideas answer the point's question, and nothing else.
- *The author's*: the point sums up its grouping. It says what the ideas together
  mean, not more and not less.

### `pyramid.InductiveGrouping`

Ideas of one kind side by side.

- `kind`: the plural noun each idea is one of, such as "reasons", "steps" or "risks".
  - *The author's*: every idea is one of that kind. If one is not, the kind is wrong
    or the idea belongs elsewhere.
- `order`: `InductiveOrder.TIME` (steps), `STRUCTURE` (parts of a whole) or `DEGREE`
  (the most important first).
  - *The author's*: the ideas are in that order.
- *The author's*: the ideas are MECE. No two overlap, and together they leave out
  nothing the point claims.

### `pyramid.DeductiveGrouping`

A chain of reasoning: `premises`, then the `conclusion`, its last idea.

- *The author's*: the conclusion follows from the premises. Typically these are a
  statement about the world, a statement about the case at hand, and what follows.
- *The author's*: a chain has no more than four ideas. A longer argument is better
  told inductively: the reasons side by side.
- *The author's*: the point above rests on the conclusion. It says what the chain
  establishes, often "since" the reason.

## An idea: `pyramid.PyramidIdea`

- `statement`: a whole sentence that says something.
  - *The author's*: a title such as "Costs" says nothing; "Costs fall by a third"
    does.
- *The package's*: an idea stands in one place only (`IdeaInTwoPlaces`). The package
  raises only for an idea equal in everything, its evidence or grouping too.
- *The author's*: no statement is said in two places. Two ideas with one statement but
  other evidence, or one with ideas under it and one without, pass the package's check,
  so look for them yourself.
- `pyramid.SummarisingIdea`: an idea with a grouping under it (`support`).
- `pyramid.EvidencedIdea`: an idea at the bottom, borne out by `evidence`, or by nothing
  when it needs no showing.

## Evidence: `pyramid.PyramidEvidence` and `pyramid.PyramidExhibit`

- `fact`: what the evidence shows, as a sentence. It is said in the video.
- `source`: where it comes from, such as an experiment or a paper. It is written on
  screen and not said.
- `exhibit` (`PyramidExhibit` only): the video shown while the fact is said.
  - *The author's*: the exhibit shows that very fact.
  - Footage keeps its own length. It must last at least as long as its fact is said,
    or the production raises `NarrationOverrun`.
- *The author's*: every evidenced idea that makes a claim the audience may doubt has
  evidence.

## How the video tells it

`pyramid_storyboard.PyramidNarrative` tells the pyramid from the top down:

1. The introduction.
2. The governing thought with the key line.
3. Each summarising idea with its grouping, in reading order.
4. Each evidenced idea that has evidence: its facts, then one scene per exhibit.
5. A recap: the key line, then the governing thought.

Every idea and fact is one line of narration. Use this to estimate the video's length:
about five seconds per line.
