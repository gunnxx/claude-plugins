---
name: harness-explainer
description: Write a standalone HTML page that explains how an AI agent's harness works and what its training changes, from the code and one recorded episode, and build a step-by-step viewer of that episode in which every model request, tool call and result is one step. The page has two parts, training and one episode, with flow diagrams that mark what is fixed, what is learned and what is outside, shortened code of the loops with line numbers, and the recorded episode event by event. Use this whenever the user asks how a harness, agent loop or scaffold works, what "harness training", "harness learning", pre-training or post-training of a harness changes, where learned prompts, hooks, tools or skills are injected, to diagram or document a harness or its training loop, to compare two harnesses, or to step through one rollout request by request, even if they only say "help me understand this harness" or "show me what the model is sent".
---

# Harness explainer and step-by-step episode viewer

Two results, both plain HTML that opens from disk:

- **Explainer page**: what the harness is, which parts training edits, and how one episode runs through the code.
- **Episode viewer**: one recorded episode, one step per model request, tool call and result, with a formatted
  and a raw view.

They are for a person who knows a simple tool-calling loop and nothing about this harness. Every claim comes from
the code or from a recording, and what could not be established is said next to the claim.

For success rates over many episodes, or a replay that plays like a video, use `harness-report-and-viz` instead.

Bundled files, paths relative to this skill's folder:

| File | Use |
| --- | --- |
| `assets/explainer.html` | Skeleton of the page: the styles, the theme button and one example of every component. Copy it and fill it |
| `assets/viewer_example.html` | A finished viewer for one harness (a game-playing loop on a robot simulator). The layout and the script are the starting point for another harness |
| `assets/build_viewer_example.py` | The builder that fills that viewer from one run folder. An example of the mapping, not a general tool |
| `scripts/check_page.py` | Finds unbalanced tags, links without a target, requests to other sites, placeholders left in, missing media. Standard library only |
| `scripts/shoot.py` | Screenshots a page in light and dark with headless Firefox and cuts it into slices to read. Needs `pillow` |

```bash
python3 <skill>/scripts/check_page.py page.html viewer/index.html
uv run --no-project --with pillow python <skill>/scripts/shoot.py page.html <scratch folder>
```

## 1. Collect the facts before writing

Read the code at the commit that is checked out, and say which commit in the footer.

- **The loop.** Find the function that sends a request, the one that runs a tool call, and the one that steps the
  environment. Note file and line of each. Note what ends a turn and what ends an episode.
- **One request.** Find where the request body is assembled: where the system prompt, the tool list and the
  conversation come from, and what is resent each time.
- **What training edits.** List the files or fields a training run may change, who writes them (a proposer model, a
  coding agent, a group of agents), and the exact points of the loop that read them.
- **How an edit is tested.** Find the rule that keeps or drops a change, the score it uses, and who computes the
  score. If changes are installed without a comparison, say so.
- **What the model is told.** Copy the goal text. The goal and the score are different things with different
  readers; keep them apart.
- **One recorded episode.** Pick a real run and read its files: the prompt, the tools, every call and result,
  token counts, how it ended. Count from the files, not from a log line or memory.

Sort everything into three kinds, which every figure and table then uses:

| Kind | Meaning | Drawn as |
| --- | --- | --- |
| Fixed | Code and text people wrote, which training never changes | plain outline |
| Learned | Text or code a model writes during training | tinted, dashed |
| Outside | The model and the environment | grey |

Keep a list of what you could not see: learned files kept outside the repository, judges installed elsewhere,
code read at another commit. Each item goes into a note beside the claim it limits, and into the hand-over.

If the recorded episode used nothing learned, the page still shows where learned things would go. Mark every such
example as invented, in the text beside it. Never present a reconstructed learned file as a real one.

## 2. The explainer page

Copy `assets/explainer.html`. The order below works for most harnesses; drop a section that has nothing to say.

**Opening.** Two sentences: what the harness is, and what training edits. Then "the weights are not trained".
Then one paragraph on the two parts, and the two tables of contents.

**Part 1. What is trained, and how training works**

1. What is trained, and who changes it: a training figure, a run-time figure, and the table of who decides what.
2. Where the trained files are used at run time: one row per point of the loop that reads something learned.
3. One request, with the learned slots: the `.req` component, plain rows copied from the recording.
4. One section per training mode, each with its steps as a numbered list.
5. What the model is told, and how play is scored.
6. Where learned things are kept, and what is not in the repository.

**Part 2. How the code runs one episode**

1. Overview: the base loop as a figure, and how it differs from a chat agent.
2. The nested loops, with code: a table of loop, file and line, what it does; then each loop shortened to the
   lines that carry the idea, with a comment on those lines; then what the action tool does when it is called,
   how one request is assembled, and a table of numbers from the recorded episode.
3. Steps 1 to N through the code, in the order an episode meets them. Each ends by saying which learned part
   acts there.
4. One recorded episode, event by event: the `.trace` component.
5. How another environment or benchmark differs, as a table of what is replaced and what stays.

Rules that keep the page readable:

- Each section starts with the `.file` line naming the files it was written from, then a heading, then a first
  sentence that states the section's point.
- A figure has at most about eight boxes and one idea. Draw the run-time loop once without learned parts and once
  with numbered marks where learned parts enter, and give the marks the same numbers as the table below it.
- Code is shortened, never changed in meaning: keep real names, cut error handling, and give file and line.
- Numbers are exact and have units: "16 requests", "900 ticks (45 s)".
- Plain words, short sentences, no jargon the page has not introduced. An analogy to ordinary deep learning
  (weights, optimizer step, loss) helps once, as a table.
- State the limits where they apply: "I have not seen a real learned file", "that mapping is my reading".

SVG conventions: `viewBox` 880 wide, classes `bx`, `bx-learn`, `bx-out`, `ln`, `ah`, `t-b`, `t-s`, `mk`. Use
`figure.wide` so the figure is wider than the text column. Give every arrow marker its own id.

## 3. The episode viewer

Look at `assets/viewer_example.html` and `assets/build_viewer_example.py` first. The viewer is a page that reads
`window.EPISODE` from a `data.js` beside it; the builder writes that file from a run folder and copies the media.

For another harness, write a new builder and adapt the page:

- **Steps follow the harness's own order.** In the example an act runs at once, so a decision is request, play,
  resulting screen. In a harness that only stores the action and executes it after the turn, a decision is
  observation, tool calls, action, closing message, execution. Do not force one order on the other.
- **One step kind, one render function.** The page has a formatted and a raw renderer per kind (`VIEW` and
  `RAW`). Add a kind for anything this harness has: a skill read, a calculator, a compaction, a side question.
- **Leave out what the harness does not have.** No empty panels for tools or memory that never appear.
- **Show the raw request.** The raw view gives the body as it was sent: where the prompt and tools sit, which
  items are new in this request, and the token counts the server returned.
- **Mark what the model does not see.** Simulator state or a success check shown for the reader must say so.
- **Keep the data honest.** Copy values from the files. If a reasoning summary is empty, show that it is empty.
  The builder should fail loudly when a count it relies on does not add up, as the example does for the request
  indexes.
- The data goes in a `.js` file because a page opened from disk cannot fetch a JSON file.

Link the viewer from the explainer's "numbers from the recorded episode" with a relative path. A page published
without the viewer's folder should name the folder as text instead of linking to it.

## 4. Check, then hand over

Run `scripts/check_page.py` on both pages, then `scripts/shoot.py` and read the slices: the top, one figure, one
table, the code blocks and the trace, in light and in dark. The viewer sets its own theme from the browser, so
shoot it once. Check that

- no figure is cut off or needs sideways scrolling at 1100 px,
- every figure's marks match the numbers in its table,
- the numbers on the page match a fresh count from the recording,
- for the viewer, the builder's own counts agree (requests, calls, ticks or steps per action).

Say what was not checked: clicks, keys and video playback cannot be confirmed from a screenshot.

Write the pages outside the repository unless the user names a place in it. They quote prompts, recordings and
internal code, so publish or upload them only when the user asks. In the hand-over give the paths, what each page
covers, and the list of what could not be seen or verified.
