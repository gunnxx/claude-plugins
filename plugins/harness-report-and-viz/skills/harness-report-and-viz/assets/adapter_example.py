import json
from pathlib import Path
from typing import Any

FPS = 20
"""Ticks in a second of the robot's or game's own time, which is also the video's frame rate."""


def read(path: Path) -> list[dict[str, Any]]:
    """Reads a file of JSON lines.

    Args:
        path: The file.

    Returns:
        Its lines.
    """
    return [json.loads(x) for x in path.read_text("utf-8").splitlines()]


def step(action: dict[str, Any], start: int, end: int) -> dict[str, Any]:
    """Puts one command in words. Rewrite this for the commands of your harness.

    Args:
        action: The command as the model sent it.
        start: The tick it began at.
        end: The tick it ended at.

    Returns:
        The step as the viewer shows it.
    """
    fields = [f"{k} {v}" for k, v in action["args"].items()]
    return {"name": action["name"], "fields": fields, "more": [], "from": start, "to": end, "asked": action["ticks"]}


def episode(runs: Path, experiment: str, task: str, seed: int) -> dict[str, Any]:
    """Gathers one episode for the viewer, from a made-up log format.

    Args:
        runs: The folder of the experiments.
        experiment: The experiment's folder name.
        task: The task.
        seed: The episode's seed.

    Returns:
        The episode as ``references/formats.md`` describes it, ``video`` being a path.
    """
    folder = runs / experiment / task / f"seed-{seed:04d}"
    facts = json.loads((folder / "episode.json").read_text("utf-8"))

    # Count the ticks each command really played, since the last act can be cut short
    turns, tick = [], 0
    for row in read(folder / "turns.jsonl"):
        turn = {"think_s": row["think_s"], "reason": row.get("reason"), "headlines": [], "from": tick, "steps": []}
        for action in row["actions"]:
            turn["steps"].append(step(action, tick, tick + action["played"]))
            if action["played"] < action["ticks"]:
                turn["steps"][-1]["cut"] = "success" if facts["success"] else "time ran out"
            tick += action["played"]
        turn["to"] = tick
        turns.append(turn)

    # A condition's mark goes where it became true for good, and those false at the end are listed
    checks = read(folder / "checks.jsonl")
    milestones, unmet = [], []
    for name, words in facts["conditions"].items():
        on = [row[name] for row in checks]
        if not on[-1]:
            unmet.append(words["sentence"])
        elif not on[0]:
            milestones.append({"tick": len(on) - on[::-1].index(False), "label": words["label"]})
    return {
        "task": task, "seed": seed, "goal": facts["goal"], "note": facts.get("note"),
        "method": facts["method"], "fps": FPS, "unit": "ticks", "views": ["Left camera", "Wrist camera"],
        "result": {"success": facts["success"], "label": "Success" if facts["success"] else facts["outcome"].capitalize()},
        "turns": turns, "milestones": milestones, "unmet": unmet, "video": folder / "cameras.mp4",
    }  # fmt: skip
