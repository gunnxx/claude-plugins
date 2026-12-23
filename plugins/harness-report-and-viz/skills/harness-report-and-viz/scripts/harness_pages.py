import argparse
import base64
import csv
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
from types import ModuleType
from typing import Any

ASSETS = Path(__file__).resolve().parent.parent / "assets"
"""The page templates and the fonts."""

PARTS = [("success", "Success"), ("timeout", "Timeout"), ("failure", "Failure")]
"""The outcomes of an episode, in the order of the bar. ``outcomes`` of ``report.json`` replaces them."""

MEANS = {
    "success": "the task was done",
    "timeout": "the episode’s time ran out while the model was still trying",
    "failure": "the model ended the episode itself, but the task was not done",
}
"""What each outcome means, for the legend."""


def outcomes(about: dict[str, Any]):
    """Takes the outcomes of a report from its ``report.json``, if it names its own.

    Args:
        about: The report's ``report.json``.
    """
    if chosen := about.get("outcomes"):
        PARTS[:] = [(key, name) for key, name, _ in chosen]
        MEANS.update({key: text for key, _, text in chosen})


def legend() -> str:
    """Builds the list that says what each outcome means."""
    items = "".join(f'<li><i class="{key}"></i><b>{name}</b>: {escape(MEANS[key])}</li>' for key, name in PARTS)
    return f'<ul class="legend">{items}</ul>'


EMBEDDED_WIDTH = 1152
"""Width in pixels of the video of an episode inside a report, all views together."""


# ========
# Episodes
# ========


def load_adapter(runs: Path) -> ModuleType:
    """Loads the project's ``adapter.py``.

    Args:
        runs: The folder of the experiments.

    Returns:
        The module, with its function ``episode``.
    """
    path = runs / "adapter.py"
    if not path.is_file():
        raise SystemExit(f"{path} is missing: write it as references/formats.md says")
    spec = importlib.util.spec_from_file_location("adapter", path)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(runs))
    spec.loader.exec_module(module)
    return module


def encode(source: Path, width: int | None, crf: int, gop: int) -> str:
    """Encodes a recording so that every browser plays it.

    Args:
        source: The video, one frame a tick.
        width: Its new width in pixels, or None to keep it.
        crf: Quality of x264, lower is better.
        gop: Frames from one full picture to the next. More is smaller but slower to jump in.

    Returns:
        The MP4 file as a data URI.
    """
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is needed to encode the videos")
    size = f"scale='min({width},iw)':-2:flags=lanczos" if width else "scale=trunc(iw/2)*2:trunc(ih/2)*2"
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "video.mp4"
        command = ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(source), "-an", "-c:v", "libx264"]
        command += ["-vf", size, "-crf", str(crf), "-preset", "slow", "-g", str(gop)]
        command += ["-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
        subprocess.run(command, check=True)
        return "data:video/mp4;base64," + base64.b64encode(out.read_bytes()).decode()


def check_episode(data: dict[str, Any]):
    """Stops with a clear message when the adapter's answer cannot be shown.

    Args:
        data: What the adapter returned.
    """
    missing = {"task", "seed", "goal", "fps", "views", "result", "turns", "milestones", "unmet", "video"} - data.keys()
    if missing:
        raise SystemExit(f"the adapter's episode lacks {sorted(missing)}")
    if not data["turns"]:
        raise SystemExit("the episode has no turns")

    # The turns must follow each other without a gap, or the actions drift away from the video
    tick = 0
    for i, turn in enumerate(data["turns"], 1):
        if turn["from"] != tick or turn["to"] < tick:
            raise SystemExit(f"turn {i} goes from {turn['from']} to {turn['to']}, but the one before ended at {tick}")
        tick = turn["to"]


def episode(runs: Path, experiment: str, task: str, seed: int, width: int | None, crf: int, gop: int) -> dict[str, Any]:
    """Gathers what the viewer shows of one episode.

    Args:
        runs: The folder of the experiments.
        experiment: The experiment's folder name.
        task: The task.
        seed: The episode's seed.
        width: See :func:`encode`.
        crf: See :func:`encode`.
        gop: See :func:`encode`.

    Returns:
        The adapter's episode with its video embedded.
    """
    try:
        data = load_adapter(runs).episode(runs, experiment, task, seed)
    except FileNotFoundError as error:
        raise SystemExit(f"no recording of {task} seed {seed} in {experiment}: {error.filename} is missing") from error
    check_episode(data)
    data["video"] = encode(Path(data["video"]), width, crf, gop)
    return data


def as_script(data: dict[str, Any]) -> str:
    """Writes data as JSON that cannot end the script element it is put in.

    Args:
        data: The data.

    Returns:
        The JSON.
    """
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")


def fill(page: str, values: dict[str, str]) -> str:
    """Puts texts in the ``<!--KEY-->`` places of a template.

    Args:
        page: The template.
        values: The text of each key.

    Returns:
        The page.
    """
    for key, text in values.items():
        page = page.replace(f"<!--{key}-->", text)
    return page


# =======
# Results
# =======


def outcome(row: dict[str, str]) -> str:
    """Tells how an episode ended.

    Args:
        row: Its line of ``episodes.csv``.

    Returns:
        A key of :data:`PARTS`.
    """
    if row["outcome"] not in dict(PARTS):
        raise SystemExit(f"episodes.csv: outcome must be one of {', '.join(dict(PARTS))}, not {row['outcome']!r}")
    return row["outcome"]


def partial(row: dict[str, str]) -> float | None:
    """Reads the partial success of an episode.

    Args:
        row: Its line of ``episodes.csv``.

    Returns:
        The share of the task's steps the episode reached, or None without the columns
        ``steps`` and ``steps_reached``.
    """
    if not row.get("steps"):
        return None
    share = int(row["steps_reached"]) / int(row["steps"])
    if not 0 <= share <= 1 or (row["outcome"] == "success" and share < 1):
        raise SystemExit(f"episodes.csv: {row['task']} seed {row['seed']} reached {row['steps_reached']} of {row['steps']} steps")
    return share


def mean(episodes: list[tuple[str, float | None]]) -> str:
    """Writes the average partial success.

    Args:
        episodes: Outcome and partial success of each episode.

    Returns:
        The share, or nothing when an episode has none.
    """
    shares = [share for _, share in episodes]
    return "" if None in shares else percent(sum(shares), len(shares))


def percent(part: float, whole: int) -> str:
    """Writes a share with one decimal, halves rounded up.

    Args:
        part: The count, or the sum of shares.
        whole: The total.

    Returns:
        The share.
    """
    return f"{100 * part / whole + 1e-9:.1f}%"


def bar(counts: Counter, small: bool = False) -> str:
    """Draws the outcomes as one divided bar.

    Args:
        counts: Episodes by outcome.
        small: Draw it thin and without numbers, for a table.

    Returns:
        The HTML.
    """
    n = sum(counts.values())
    out = ""
    for key, name in PARTS:
        if counts[key]:
            share = percent(counts[key], n)
            # A number that has no room stays in the tooltip
            text = share if not small and counts[key] / n >= 0.07 else ""
            out += f'<span class="{key}" style="flex:{counts[key]}" tabindex="0" data-tip="{name}: {counts[key]} of {n} ({share})">{text}</span>'
    label = ", ".join(f"{name} {counts[key]} of {n}" for key, name in PARTS)
    return f'<div class="bar{" small" if small else ""}" role="img" aria-label="{label}">{out}</div>'


def table(first: str, body: str, steps: bool) -> str:
    """Wraps rows of outcomes in a table.

    Args:
        first: Heading of the first column.
        body: The rows.
        steps: Whether the rows end with the partial success.

    Returns:
        The HTML.
    """
    head = "".join(f'<th class="n">{name}</th>' for _, name in PARTS)
    head += '<th class="n">Partial success</th>' if steps else ""
    return f'<div class="scroll"><table class="tasks"><thead><tr><th>{first}</th><th>Outcome</th>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def line(label: str, episodes: list[tuple[str, float | None]], steps: bool, total: bool = False) -> str:
    """Writes one row of such a table.

    Args:
        label: HTML of the first cell.
        episodes: Outcome and partial success of each episode.
        steps: Whether the table has a column for the partial success.
        total: Make the row stand out.

    Returns:
        The HTML.
    """
    c = Counter(o for o, _ in episodes)
    cells = "".join(f'<td class="n">{percent(c[key], len(episodes))}</td>' for key, _ in PARTS)
    cells += f'<td class="n">{mean(episodes)}</td>' if steps else ""
    return f"<tr{' class=sum' if total else ''}><th>{label}</th><td>{bar(c, True)}</td>{cells}</tr>"


def column(name: str, drawn: str, over: str = "") -> str:
    """Puts an upright bar between the text above it and its tilted name.

    Args:
        name: HTML of the name.
        drawn: The bar.
        over: HTML of the text above it.

    Returns:
        The HTML.
    """
    return f'<div class="col"><div class="dim">{over}</div>{drawn}<div class="name"><span>{name}</span></div></div>'


def results(
    runs: Path, experiments: list[str], groups: list[list[str]], waiting: list[str] | None = None, partly: str | None = None
) -> tuple[str, str]:
    """Builds one bar for each experiment and the breakdown by group and task.

    Args:
        runs: The folder of the experiments.
        experiments: Their folder names.
        groups: Key, title and description of each group of tasks, or nothing.
        waiting: Draw the overall bars upright, side by side, then an empty one for each name here.
            None draws them lying, one below the other.
        partly: What the partial success is, when it is not the share of steps reached at any time.

    Returns:
        The HTML of the bars and of the breakdown.
    """
    # Read the outcomes of every experiment, by group and task
    data: dict[str, dict[tuple[str, str], list[tuple[str, float | None]]]] = {}
    goals: dict[str, str] = {}
    overall = ""
    drawn: list[tuple[str, Counter, str]] = []
    for experiment in experiments:
        about = json.loads((runs / "report" / experiment / "report.json").read_text("utf-8"))
        own = defaultdict(list)
        with (runs / experiment / "episodes.csv").open(encoding="utf-8", newline="") as file:
            for row in csv.DictReader(file):
                own[row.get("group") or "" if groups else "", row["task"]].append((outcome(row), partial(row)))
                goals.setdefault(row["task"], row.get("goal") or "")
        data[escape(about.get("short") or f"{about['name']} {about.get('interface', '')}")] = own
        outcomes = [o for v in own.values() for o in v]
        share = f"<br>Partial success <b>{mean(outcomes)}</b>" if mean(outcomes) else ""
        if waiting is not None:
            over = f"<b>{mean(outcomes)}</b><br>partial" if mean(outcomes) else ""
            drawn.append((list(data)[-1], Counter(o for o, _ in outcomes), over))
            continue
        name = f"<b>{escape(about['name'])} <small>{escape(about.get('interface', ''))}</small></b>"
        overall += f'<div class="exp">{name}{bar(Counter(o for o, _ in outcomes))}<span class="dim">{len(outcomes)} episodes{share}</span></div>'
    if waiting is not None:
        # An experiment that is not finished yet says so above its bar
        full = max(c.total() for _, c, _ in drawn)
        for name, counts, over in drawn:
            part = f"<b>{counts.total()} of {full}</b><br>episodes<br>" if counts.total() < full else ""
            overall += column(name, bar(counts), part + over)
        overall += "".join(column(escape(name), '<div class="bar empty"><span>no result yet</span></div>') for name in waiting)
        overall = f'<div class="cols">{overall}</div>'
    several = len(data) > 1
    steps = any(mean(v) for own in data.values() for v in own.values())
    if steps:
        overall += f'<p class="dim"><b>Partial success</b> {escape(partly)}</p>' if partly else (
            '<p class="dim"><b>Partial success</b> is the average share of a task’s steps that the model reached at any time in an '
            "episode, also when a step was lost again later. A success counts as 100%. It stands next to the success rate and does not replace it.</p>"
        )
    used = {g for own in data.values() for g, _ in own}
    unknown = used - {g[0] for g in groups}
    if groups and unknown:
        raise SystemExit(f"report.json names no group {sorted(unknown)}")

    # The groups first, so that it is clear how they make up the overall result
    breakdown = ""
    if groups:
        rows = ""
        for key, title, _ in [[None, "Overall", ""], *groups]:
            for i, (name, own) in enumerate(data.items()):
                chosen = [v for (g, _), v in own.items() if key in (None, g)]
                if not chosen:
                    continue
                outcomes = [o for v in chosen for o in v]
                label = f"<b>{escape(title)}</b>" if not i else ""
                label += f"<em>{name}</em>" if several else ""
                rows += line(f"{label}<small>{len(chosen)} tasks, {len(outcomes)} episodes</small>", outcomes, steps, key is None)
        breakdown += "<h3>By group</h3>" + table("Group", rows, steps)

    # Then every task, the best first
    most = max(len(v) for own in data.values() for v in own.values())
    for key, title, what in groups or [["", "By task", ""]]:
        tasks = {t for own in data.values() for g, t in own if g == key}
        wins = {t: sum(o == "success" for own in data.values() for o in own.get((key, t), [])) for t in tasks}
        rows = ""
        for name, own in data.items():
            outcomes = [o for t in tasks for o in own.get((key, t), [])]
            if outcomes:
                rows += line(f"<b>These {len(tasks)} tasks together</b>" + (f"<em>{name}</em>" if several else ""), outcomes, steps, True)
        for task in sorted(tasks, key=lambda t: (-wins[t], t)):
            head = f"<b>{escape(task)}</b>" + (f"<small>{escape(goals[task])}</small>" if goals[task] else "")
            for name, own in data.items():
                if outcomes := own.get((key, task), []):
                    # A task that is not finished yet says so, since its rate rests on fewer episodes
                    few = f"<em>{len(outcomes)} of {most} episodes</em>" if len(outcomes) < most else ""
                    rows += line(head + (f"<em>{name}</em>" if several else "") + few, outcomes, steps)
                    head = ""
        breakdown += f"<h3>{escape(title)}</h3>" + (f'<p class="dim">{escape(what)}</p>' if what else "") + table("Task", rows, steps)
    return overall, breakdown


# ======
# Report
# ======


def controls(about: dict[str, Any]) -> str:
    """Builds the table of what the model can do.

    Args:
        about: The experiment's ``report.json``.

    Returns:
        The HTML, empty when the report has no such table.
    """
    if not (c := about.get("controls")):
        return ""
    rows = "".join(f"<tr><td><code>{escape(a)}</code></td><td>{escape(b)}</td></tr>\n" for a, b in c["rows"])
    head = "".join(f"<th>{escape(h)}</th>" for h in c["head"])
    return (
        f"<h2>{escape(c['title'])}</h2>\n<p>{escape(c['text'])}</p>\n"
        f'<div class="scroll"><table class="cmd"><thead><tr>{head}</tr></thead><tbody>\n{rows}</tbody></table></div>'
    )


def ended(data: dict[str, Any], chosen: dict[str, Any]) -> str:
    """Tells in which section of the report an episode belongs.

    Args:
        data: The adapter's episode.
        chosen: Its entry in ``qualitative.json``, whose ``outcome`` goes first.

    Returns:
        A key of :data:`PARTS`.
    """
    if key := chosen.get("outcome"):
        if key not in dict(PARTS):
            raise SystemExit(f"qualitative.json: outcome must be one of {', '.join(dict(PARTS))}, not {key!r}")
        return key
    if data["result"]["success"]:
        return "success"
    # An outcome of the report's own is told by its name, as a timeout is
    label = data["result"]["label"].lower()
    return next((key for key, name in PARTS if key != "success" and label.startswith(name.lower())), "failure")


def reached(steps: list[dict[str, Any]]) -> str:
    """Writes the steps of an episode that did not succeed.

    Args:
        steps: Its entry in ``steps.json``.

    Returns:
        The HTML.
    """
    items = ""
    for step in steps:
        state = "not reached" if step["tick"] is None else "reached" if step["kept"] else "reached, then lost"
        mark = "✗" if step["tick"] is None else "✓"
        items += f"<li>{mark} {escape(step['label'])} <span>{state}</span></li>"
    return f'<ul class="steps">{items}</ul>'


def chosen_episodes(folder: Path) -> tuple[str, str, str]:
    """Builds the part with the episodes that play.

    Args:
        folder: The report's folder.

    Returns:
        The HTML of the part, the viewer it uses and the viewer's script, all empty without
        a ``qualitative.json``.
    """
    if not (folder / "qualitative.json").is_file():
        return "", "", ""

    # Each episode plays in a shadow root, so that the styles of page and viewer stay apart
    view = (ASSETS / "viewer.html").read_text("utf-8")

    def between(start: str, end: str) -> str:
        """Takes the part of the viewer's page between two texts."""
        return view.split(start, 1)[1].split(end, 1)[0]

    style = between("<style>", "</style>").replace(":root{", ":host{").replace("body{margin:0", ".view{margin:0")
    style += ".view main{max-width:none;padding:8px 0 26px}.view .eyebrow{display:none}.view h1{font-size:20px}.view .cams{margin-top:14px}"
    viewer = f'<template id="viewer"><style>{style}</style><div class="view">{between("<body>", "<style>/* embedded fonts */")}</div></template>'

    # One section for each outcome, in the order of the file
    sections = {key: "" for key, _ in PARTS}
    chosen = json.loads((folder / "qualitative.json").read_text("utf-8"))
    path = folder.parents[1] / folder.name / "steps.json"
    steps = json.loads(path.read_text("utf-8")) if path.is_file() else {}
    for e in chosen:
        path = folder / "episodes" / f"{e['task']}-seed-{e['seed']}.json"
        if not path.is_file():
            raise SystemExit(f"{path} is missing: run the command episodes first")
        data = json.loads(path.read_text("utf-8"))
        why = f' <span class="why">{escape(e["reason"])}</span>' if e.get("reason") else ""
        note = f'<p class="note">{escape(e["analysis"])}</p>' if e.get("analysis") else ""
        key = ended(data, e)
        if key != "success" and (found := steps.get(f"{e['task']} {e['seed']}")):
            why += f' <span class="why">{sum(s["tick"] is not None for s in found)} of {len(found)} step{"s" if len(found) > 1 else ""}</span>'
            note += reached(found)
        sections[key] += (
            f'<details class="ep"><summary>{escape(e["task"])}{why}</summary>{note}<div class="play"></div>'
            f'<script type="application/json">{as_script(data)}</script></details>'
        )
    text = (
        f'<h2>Qualitative results</h2>\n<p class="dim">{len(chosen)} hand-picked episodes. Open one to play it. Thinking is shown about '
        "three times faster than it was, while the actions play at their real speed.</p>\n"
    )
    for key, name in PARTS:
        title = name + ("es" if name.endswith("s") else "s")
        text += f"<h3>{title}</h3>\n{sections[key]}\n" if sections[key] else ""
    return text, viewer, between("/*VIEWER*/", "/*END*/")


# ========
# Commands
# ========


def page(runs: Path, experiment: str, task: str, seed: int):
    """Writes ``viz/<experiment>/<task>-seed-<seed>.html``.

    Args:
        runs: The folder of the experiments.
        experiment: The experiment's folder name.
        task: The task.
        seed: The episode's seed.
    """
    data = episode(runs, experiment, task, seed, None, 24, 10)
    text = (ASSETS / "viewer.html").read_text("utf-8")
    text = text.replace("/*TITLE*/", escape(f"{task} seed {seed}, {experiment}"))
    text = text.replace("/*FONTS*/", (ASSETS / "fonts.css").read_text("utf-8")).replace("/*DATA*/", as_script(data))
    out = runs / "viz" / experiment / f"{task}-seed-{seed}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, "utf-8")
    print(out, f"{out.stat().st_size / 1e6:.1f} MB, {len(data['turns'])} turns")


def episodes(runs: Path, experiment: str):
    """Writes ``report/<experiment>/episodes/``, what the report plays.

    Args:
        runs: The folder of the experiments.
        experiment: The experiment's folder name.
    """
    folder = runs / "report" / experiment
    (folder / "episodes").mkdir(exist_ok=True)
    total = 0
    for e in json.loads((folder / "qualitative.json").read_text("utf-8")):
        data = episode(runs, experiment, e["task"], e["seed"], EMBEDDED_WIDTH, 32, 60)
        out = folder / "episodes" / f"{e['task']}-seed-{e['seed']}.json"
        out.write_text(json.dumps(data, ensure_ascii=False), "utf-8")
        total += out.stat().st_size
        print(out.name, f"{out.stat().st_size / 1e6:.1f} MB,", data["result"]["label"])
    print(f"together {total / 1e6:.1f} MB")


def report(runs: Path, experiment: str):
    """Writes ``report/<experiment>/index.html``.

    Args:
        runs: The folder of the experiments.
        experiment: The report's folder name, an experiment or a comparison of several.
    """
    folder = runs / "report" / experiment
    about = json.loads((folder / "report.json").read_text("utf-8"))
    outcomes(about)
    waiting = about.get("placeholders", []) if about.get("chart") == "columns" else None
    overall, breakdown = results(runs, about.get("experiments") or [experiment], about.get("groups") or [], waiting, about.get("partial_text"))
    chosen, viewer, script = chosen_episodes(folder)
    caveat = f'<p class="dim" style="margin-top:6px">{escape(about["caveat"])}</p>' if about.get("caveat") else ""
    findings = "".join(f"<p>{escape(text)}</p>" for text in about.get("findings") or [])
    values = {
        "TITLE": escape(about["title"]), "NAME": escape(f"{about['name']} {about.get('interface', '')}".strip()),
        "INTRO": escape(about["intro"]), "CONTROLS": controls(about), "LEGEND": legend(), "OVERALL": overall, "FINDINGS": findings,
        "CAVEAT": caveat,
        "BREAKDOWN": breakdown, "VIEWER": viewer, "SCRIPT": script, "FONTS": (ASSETS / "fonts.css").read_text("utf-8"),
    }  # fmt: skip
    # The episodes last, since their text is the recordings' own
    text = fill(fill((ASSETS / "report.html").read_text("utf-8"), values), {"QUALITATIVE": chosen})
    out = folder / "index.html"
    out.write_text(text, "utf-8")
    print(out, f"{out.stat().st_size / 1e6:.1f} MB")


def main():
    """Runs one command."""
    parser = argparse.ArgumentParser(description="Reports and episode pages of an agent's evaluation runs.")
    parser.add_argument("--runs", type=Path, default=Path("runs"), help="the folder of the experiments, default ./runs")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("page", help="the page of one episode")
    one.add_argument("experiment")
    one.add_argument("task")
    one.add_argument("seed", type=int)
    for name, text in (("episodes", "prepare the episodes of qualitative.json"), ("report", "build the report")):
        commands.add_parser(name, help=text).add_argument("experiment")
    args = parser.parse_args()
    runs = args.runs.resolve()
    if args.command == "page":
        page(runs, args.experiment, args.task, args.seed)
    else:
        {"episodes": episodes, "report": report}[args.command](runs, args.experiment)


if __name__ == "__main__":
    main()
