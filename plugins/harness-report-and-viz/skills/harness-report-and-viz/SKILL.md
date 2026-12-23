---
name: harness-report-and-viz
description: Turn the recorded runs of an AI agent or harness (robotics, games, computer use) into standalone HTML pages. One is an evaluation report per experiment, with the success, timeout and failure rates as one divided bar, a breakdown by task, and chosen episodes that play inside it. The other is a replay page of a single episode, with camera or screen views, a timeline, and the model's reason and action in two speech bubbles. Use this whenever the user asks to report, summarize or present eval results of a harness, agent or policy, to visualize, replay or inspect an episode, rollout or trajectory, to compare two harness conditions or interfaces, to add success and failure examples to a report, or to organize runs, reports and visualizations by experiment, even if they only say "make a report of this run" or "show me what happened in this episode".
---

# Harness reports and episode replays

Two kinds of page, both a single HTML file with everything embedded:

- **Report**, one for each experiment: what the agent can do, how often it succeeds, and episodes to watch.
- **Episode page**: what the agent saw, thought and did, turn by turn.

They are for a person who wants to understand the result in a minute. Keep them short and plain.

Bundled files, paths relative to this skill's folder:

| File | Use |
| --- | --- |
| `scripts/harness_pages.py` | builds everything. Standard library only, and `ffmpeg` for the videos |
| `assets/viewer.html`, `assets/report.html`, `assets/fonts.css` | the player, the report's page and the fonts. The report plays its episodes in the same player |
| `assets/adapter_example.py` | a full adapter for a made-up log format |
| `references/formats.md` | folder layout, `episodes.csv`, partial success, `report.json`, `qualitative.json` and the adapter. Read it before setting up a project |

```bash
python3 <skill>/scripts/harness_pages.py --runs runs page <experiment> <Task> <seed>   # viz/<experiment>/<Task>-seed-<seed>.html
python3 <skill>/scripts/harness_pages.py --runs runs episodes <experiment>             # after choosing episodes for the report
python3 <skill>/scripts/harness_pages.py --runs runs report <experiment>               # report/<experiment>/index.html
```

## 1. Set up the project once

Look for `runs/adapter.py` and `runs/report/` first. When they exist, go to the step the request needs.

Otherwise read `references/formats.md`, then look at one real recording before writing anything: which
file has the model's turns, which the actions played, which the success check, and whether the video
has one frame a tick. Write `runs/adapter.py` from that. Check it on one success and one failure with
the `page` command. If the recordings do not hold something the page shows, leave it empty and tell
the user. Never reconstruct a reason the model did not give.

## 2. One folder for each experiment

An experiment is one condition, and has the same folder name in `runs/`, `runs/report/` and `runs/viz/`.
An individual report talks about its own experiment only. A comparison is a separate report that names
the experiments it compares. Moving or renaming existing runs changes paths others may use, so do it
only when the user asked to organize them, and never while a batch is writing there.

## 3. The report

Four parts, in this order, and nothing else unless asked:

1. **Title** and two or three sentences: the model, the number of tasks and episodes, who scores them,
   and anything in the prompt that differs from the benchmark's own.
2. **Commands**: two columns. The signature in code font, such as `arm(x, y, z)`, and what it does.
3. **Overall result**: one bar divided into success, timeout and failure, then the breakdown, closed at first.
   If the user wants partial success, `references/formats.md` says how to define it and where to put it.
4. **Qualitative results**: successes, timeouts and failures apart, each closed under its task name.
   Every individual report has five of each, from different tasks where possible. With fewer than five of one kind, show them all.
   When two experiments ran the same episodes, prefer the same task and seed in both reports.

Say what a number covers. A reader who sees 34.0% at the top and 37.8% in a group asks which is right,
which is why the breakdown opens with a table of the groups and their episode counts.

Before giving numbers, count them from the recordings, not from a log line or memory. With few episodes
for each task, say that small differences can be chance. When two conditions ran the same episodes,
compare them pair by pair.

### Choosing and explaining episodes

Ask which episodes the user wants, or pick a spread of easy and hard tasks and of different failure
reasons, and say that they are hand-picked. For each failure write a reason of a few words for the title
and an analysis of one to three sentences.

The analysis must come from the recording. Read the turns, look at frames, and check the claim against
logged positions, contacts or conditions. "Dropped the cup" needs the cup's height falling. Mark what
you only suspect as a guess. Look for causes outside the model too: a success rule the instruction never
states, a limit of the action interface, or too little time. Those are often the most useful finding.

## 4. The episode page

The player is finished, so prefer changing the adapter over the template. It behaves as follows on
purpose, so keep this when you edit it:

- The views are framed apart, the timeline is below, then Reason on the left and Action on the right. The one that is happening lights up.
- The world moves at its real speed, driven by the video's own clock. Thinking is three times faster but at least 2.4 s, so it can be read.
- There is no pause before an action plays, since that looks like a lagging robot.
- It stops where the episode ends. The result's mark at the end of the timeline lights up at that moment.
- Commands are aligned text with the ticks really played, and "success after 7 of 35 ticks" when one was cut short.

## 5. Look

Warm paper background, near-black text, one red accent, Space Grotesk for headings and DM Sans for text.
Success is black, timeout beige, failure red. Light only. When the user names another brand or site,
change the tokens in `:root` of both templates and the two fonts, and check the contrast of the three
outcome colours with the text on them.

Use plain words: "the model stopped, but the task was not done", not "early termination". Percentages
have one decimal.

## 6. Check, then hand over

Open the result in a browser, for example headless Chromium, and look at a screenshot. Check that

- there are no script errors and no requests to other sites,
- every embedded episode opens and plays, and stops when its section is closed,
- an action lights up at the moment the world moves,
- nothing overflows sideways at 1280 and 390 px.

Keep a report under about 30 MB. If it is larger, choose shorter episodes or fewer.

Give the user the file's path. The pages hold recordings and results that may be private, so publish or
upload them only when the user asks for that. When two versions of a page exist, say which is current.
