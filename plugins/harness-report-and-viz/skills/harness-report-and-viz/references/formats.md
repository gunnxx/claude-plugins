# Files and formats

Read this when setting up a project, writing its adapter, or adding an experiment.

## Layout

An experiment is one condition of the harness. Its folder name is the same in three places.

```
runs/
├── README.md                  what each experiment is, and the commands to rebuild
├── adapter.py                 this project's recordings, translated for the viewer
├── <experiment>/
│   ├── episodes.csv           one line an episode
│   └── <Task>/seed-<n>/...    the recordings, in whatever layout the project has
├── report/<experiment>/
│   ├── report.json            the texts of the report
│   ├── qualitative.json       the episodes that play in it
│   ├── episodes/              built by `episodes`
│   └── index.html             built by `report`
└── viz/<experiment>/          built by `page`, one file an episode
```

`runs/` is usually ignored by git. Put hard links in `<experiment>/` when the batches already exist
elsewhere, so nothing is copied, and leave the batches as they were run.

## episodes.csv

| Column | Meaning |
| --- | --- |
| `task` | the task's name |
| `seed` | the episode's seed |
| `outcome` | `success`, `timeout` (time or step limit reached) or `failure` (ended otherwise, task not done) |
| `group` | key of the task's group, needed when `report.json` has `groups` |
| `goal` | the instruction, shown under the task's name (optional) |
| `steps`, `steps_reached` | for the partial success: how many steps the task has, and how many the episode reached at any time (optional) |

More columns are ignored, so one file can also hold tokens, times and paths. An episode that crashed
for a reason outside the agent is not a failure: run it again, or leave it out and say so in the report.

### Partial success

The share of a task's steps that an episode reached at any time, averaged over the episodes. With the two
columns above, the report shows it next to the success rate, never instead of it. How to choose the steps:

- Take them from the parts of the task's own success check, so that every success has all its steps. The
  script stops when one does not.
- What is already true at the start is not a step. If it can be broken (an item stands upright), join it
  to the step that could break it.
- Let a step count only after it held for some ticks in a row, or a touch in passing counts too.
- A task with one step scores 0 or 100%. Say so where the numbers are explained.

`<experiment>/steps.json` (optional) lists the steps under the chosen episodes that did not succeed. Its keys
are `"<Task> <seed>"`, its values lists of `{"label", "tick", "kept"}`: the step in two to five words, the tick
from which it held or null, and whether it still holds at the end.

## report.json

```json
{
  "title": "Kitchen evaluation",
  "name": "Base Harness",
  "interface": "(Keyboard Interface)",
  "short": "Keyboard",
  "intro": "Which model, how many tasks and episodes, who scores them.",
  "caveat": "With 5 episodes per task, one episode is 20%, so small differences can be chance.",
  "groups": [["single", "Single skill", "One skill, such as opening a drawer."]],
  "controls": {
    "title": "Commands", "text": "What one turn looks like.", "head": ["Command", "What it does"],
    "rows": [["move(x, y, z)", "Moves the gripper towards a point."]]
  }
}
```

`title`, `name` and `intro` are required. `outcomes` (optional) replaces the three outcomes when a benchmark tells more apart: a list of `[key, name, what it means]` in the order of the bar, the first being `success`. The page has colours for `success`, `timeout`, `failure` and `false_positive`. `episodes.csv` then uses these keys, and a recording's `label` starts with the outcome's name. `partial_text` (optional) says what the partial success is, after the words "Partial success", when a benchmark has its own measure and the columns `steps` and `steps_reached` hold that. `findings` is an optional list of paragraphs under the bars, for what the numbers mean. `short` names the experiment inside the tables of a comparison.

A comparison is a report of its own, for example `report/compare/report.json`, with
`"experiments": ["commands", "keys"]` added. It shows one bar for each, and every task once with a row
for each. It normally has no `controls` and no `qualitative.json`. `"chart": "columns"` draws
the overall bars upright, side by side, named by `short`. `"placeholders": ["Codex, keyboard"]` adds an empty
bar for each experiment still to come. An experiment with fewer episodes than the others shows
its count above its bar, and a task with fewer episodes says so in the tables.

## qualitative.json

```json
[
  {"task": "OpenDrawer", "seed": 3},
  {"task": "PlaceCup", "seed": 1, "reason": "dropped the cup", "analysis": "One to three sentences."}
]
```

Successes, timeouts and failures get a section each, told apart by the `result` of the recording:
a `label` that starts with `Timeout` is a timeout. With another word for it, add `"outcome": "timeout"`
to the entry. `reason` stands in the title, `analysis` above
the player.

## The adapter

`runs/adapter.py` has one function, `episode(runs, experiment, task, seed)`, which returns a dict.
`assets/adapter_example.py` is a full one for a made-up log format.

| Key | Meaning |
| --- | --- |
| `task`, `seed`, `goal` | the episode and its instruction, as the model got it |
| `note` | a further line of the instruction (optional) |
| `method` | name of the experiment, above the goal (optional) |
| `fps` | ticks in a second of the world's time |
| `unit` | what a tick is called in the project, default `ticks` |
| `views` | names of the pictures that stand side by side in the video, left to right. One view: `[""]` |
| `result` | `success` (bool) and `label`, such as `Success`, `Timeout`, `Failure` |
| `turns` | see below |
| `milestones` | `{"tick", "label"}` for each part of the goal, two or three words |
| `unmet` | the parts still missing at the end, as short clauses ("the jar stands upright") |
| `video` | path of the recording, **one frame a tick**, frame 0 being the start |

A turn:

| Key | Meaning |
| --- | --- |
| `think_s` | seconds the model took |
| `reason` | what the model gave as its reason, or null |
| `headlines` | short lines of its reasoning summary, a list that may be empty |
| `from`, `to` | first and last tick. The turns follow each other without a gap |
| `steps` | `name`, `fields` (list of texts), `more` (texts for a second line), `from`, `to`, `asked` (ticks asked for), `cut` (why fewer were played, such as `success`) |
| `note` | instead of steps, when nothing moved: refused, or another tool was used (optional) |

Things that go wrong:

- **Ticks asked for are not ticks played.** The last act of an episode is cut short. Count what was
  recorded, and assert that the sum equals the episode's length.
- **A video with another frame rate** or with the thinking time in it makes actions drift. Resample it
  to one frame a tick first.
- **A condition that flickers** (an object touches the plate, then leaves it) belongs where it became
  true for good, not where it was first true.
