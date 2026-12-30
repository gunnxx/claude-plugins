import argparse
import json
import logging
import shutil
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# =========
# Recording
# =========

TICKS_PER_SECOND = 20
"""Ticks of the world per second; the simulator's video has one frame per tick, so this is also its frame rate."""

VIDEO = "robocasa365/record/cameras.mp4"
"""The simulator's camera recording, relative to the run folder."""

CODEX_KEPT = (
    "game", "started", "finished", "model", "effort", "agent", "bare", "bare_from", "codex", "ended",
    "instructions_sha", "extra_prompt", "server", "thread", "interruptions", "tools",
)
"""Fields of ``codex.json`` copied into the viewer; the prompt and goal texts are shown from the session instead."""


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read a JSON Lines file.

    Args:
        path: File with one JSON object per line.

    Returns:
        The objects, in file order.
    """
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def parse_readings(text: str) -> dict[str, Any] | None:
    """Parse the robot's readings out of a tool result text.

    Args:
        text: The second text of an act's result. It is a JSON object, or a sentence followed by one.

    Returns:
        The readings, or None when the text holds no JSON object.
    """
    start = text.find("{")
    if start < 0:
        return None
    try:
        return json.loads(text[start:])
    except ValueError:
        return None


def entry_records(chunk: list[dict[str, Any]], ticks: list[dict[str, Any]], act: int) -> list[dict[str, Any]]:
    """Describe what each entry of an act's chunk did, from the simulator's per-tick record.

    Args:
        chunk: The entries of the act call.
        ticks: Rows of ``ticks.jsonl``; row ``n`` is the world after tick ``n``.
        act: Number of the act, from 1.

    Returns:
        One row per entry: its keys and buttons, the ticks it played, the command types recorded for them, and
        the gripper position before and after.
    """
    rows = []
    for command, entry in enumerate(chunk):
        played = [row for row in ticks if row["act"] == act and row["command"] == command]
        if not played:
            continue
        before = ticks[played[0]["tick"] - 1]["proprio"]["eef_position_world_m"]
        after = played[-1]["proprio"]["eef_position_world_m"]
        rows.append({
            "command": command, "keys": entry.get("keys", []), "buttons": entry.get("buttons", []),
            "ticks": len(played), "types": sorted({row["type"] for row in played}),
            "eef_before": [round(x, 3) for x in before], "eef_after": [round(x, 3) for x in after],
        })
    return rows


def build_steps(run: Path, session: list[dict[str, Any]], requests: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Turn the recorded conversation and the simulator's record into the ordered list of viewer steps.

    Args:
        run: The run folder.
        session: Rows of the session rollout file.
        requests: Rows of ``agent/requests.jsonl``.

    Returns:
        The first message, then for each act its request, its play in the game and its result, in the order
        they happened.
    """
    acts = {row["act"]: row for row in read_jsonl(run / "acts.jsonl")}
    ticks = read_jsonl(run / "robocasa365/record/ticks.jsonl")
    checks = read_jsonl(run / "robocasa365/record/checks.jsonl")
    replies = {row["n"]: row for row in requests}
    began = requests[0]["at"]
    steps: list[dict[str, Any]] = []
    calls: dict[str, dict[str, Any]] = {}
    pending: dict[str, Any] | None = None
    act = 0
    tick = 0

    for record in session:
        payload = record["payload"]

        # A usage record belongs to the request whose call came just before it
        if record["type"] == "token_usage_record":
            asked = [step for step in steps if step["kind"] == "act"]
            asked[-1]["usage"] = payload["usage"]
            continue
        if record["type"] != "response_item":
            continue

        # The only user message carries the goal text and the start screen
        if payload.get("role") == "user":
            text = "\n".join(part["text"] for part in payload["content"] if part["type"] == "input_text")
            image = next(part["image_file"] for part in payload["content"] if part["type"] == "input_image")
            steps.append({"kind": "observation", "turn": 0, "tick": 0, "item": record["n"], "text": text,
                          "image": image})

        # A reasoning item comes in the same reply as the call after it
        elif payload.get("type") == "reasoning":
            pending = {"item": record["n"], "summary": [part["text"] for part in payload["summary"]]}

        # Each function call is one act: one request to the model, then the play in the game
        elif payload.get("type") == "function_call":
            act += 1
            arguments = json.loads(payload["arguments"])
            reply = replies[act]["reply"]
            step = {
                "kind": "act", "turn": act, "request": act, "tick": tick, "item": record["n"],
                "name": payload["name"], "arguments": arguments,
                "at": round(_seconds(replies[act]["at"]) - _seconds(began), 1),
                "reasoning": pending["summary"] if pending else None,
                "reasoning_item": pending["item"] if pending else None,
                "reply": {key: reply[key] for key in ("response_id", "status", "first_s", "total_s", "usage",
                                                      "events", "output")},
            }
            pending = None
            calls[payload["call_id"]] = step
            steps.append(step)
            played = [row["tick"] for row in ticks if row["act"] == act]
            last = {key: value for key, value in ticks[played[-1]].items() if key != "state"}
            steps.append({
                "kind": "execute", "turn": act, "tick": tick, "tick_start": played[0] - 1, "tick_end": played[-1],
                "entries": entry_records(arguments["chunk"], ticks, act), "record": acts[act],
                "tick_row": last, "check": checks[played[-1]],
            })
            tick = played[-1]

        # The output is the act's result: two texts and the screen after the last tick
        elif payload.get("type") == "function_call_output":
            call = calls[payload["call_id"]]
            texts = [part["text"] for part in payload["output"] if part["type"] == "input_text"]
            image = next(part["image_file"] for part in payload["output"] if part["type"] == "input_image")
            steps.append({
                "kind": "screen", "turn": call["turn"], "tick": tick, "item": record["n"], "texts": texts,
                "state": parse_readings(texts[-1]), "image": image,
                "request_next": call["request"] + 1 if call["request"] < len(requests) else None,
            })

    steps.append({"kind": "result", "turn": act, "tick": tick})
    return steps


def _seconds(stamp: str) -> float:
    """Convert an ISO 8601 time stamp to seconds since the epoch.

    Args:
        stamp: Time stamp as the harness writes it.

    Returns:
        Seconds since the epoch.
    """
    return datetime.fromisoformat(stamp).timestamp()


def copy_media(run: Path, items: dict[int, dict[str, Any]], out: Path) -> list[dict[str, str]]:
    """Copy the screens the model was sent and the simulator's video next to the page.

    Args:
        run: The run folder.
        items: Conversation items by number; their ``image_file`` paths are relative to the run folder.
        out: Viewer folder.

    Returns:
        Label and relative path of the video.
    """
    for payload in items.values():
        for part in payload.get("content") or payload.get("output") or []:
            if isinstance(part, dict) and part.get("type") == "input_image":
                target = out / part["image_file"]
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(run / part["image_file"], target)
    (out / "video").mkdir(exist_ok=True)
    shutil.copy2(run / VIDEO, out / "video" / "cameras.mp4")
    return [{"label": "cameras.mp4, the robot's cameras side by side", "src": "video/cameras.mp4", "file": VIDEO}]


def build(run: Path, out: Path):
    """Write the viewer folder for one recorded game-harness episode on RoboCasa.

    Args:
        run: The run folder, which holds ``codex.json`` and ``agent/sessions``.
        out: Folder to write ``index.html``, ``data.js`` and the media into.
    """
    # The session file holds the prompt, the tools, the loop settings and every conversation item
    session = read_jsonl(next((run / "agent/sessions").glob("rollout-*.jsonl")))
    by_type = {record["type"]: record["payload"] for record in session if record["type"] != "response_item"}
    items = {r["n"]: r["payload"] for r in session if r["type"] == "response_item"}
    requests = read_jsonl(run / "agent/requests.jsonl")

    # Each request sends the conversation items that its ``context`` ranges and ``more`` list name
    sent = {
        r["n"]: {"input": [k for a, b in r["context"] for k in range(a, b + 1)] + r["more"], "fields": r["fields"],
                 "output": r["reply"]["output"], "purpose": r["purpose"]}
        for r in requests
    }
    for n, request in sent.items():
        if request["input"] != list(range(1, len(request["input"]) + 1)):
            raise ValueError(f"Request {n} does not send items 1 to m; the page's input indexes would be wrong")

    codex = json.loads((run / "codex.json").read_text())
    events = read_jsonl(run / "events.jsonl")
    usage = next(event["usage"] for event in events if event["type"] == "turn.completed")
    steps = build_steps(run, session, requests)

    out.mkdir(parents=True, exist_ok=True)
    data = {
        "source": str(run),
        "codex": {key: codex[key] for key in CODEX_KEPT if key in codex},
        "episode": json.loads((run / "robocasa365/episode.json").read_text()),
        "result": json.loads((run / "robocasa365/result.json").read_text()),
        "checks": json.loads((run / "robocasa365/record/checks.json").read_text()),
        "settings": by_type["settings"]["settings"],
        "usage": usage,
        "instructions": by_type["instructions"]["instructions"],
        "tools": by_type["tools"]["tools"],
        "request": requests[0]["fields"],
        "items": items,
        "requests": sent,
        "counts": {
            "requests": len(requests),
            "calls": dict(Counter(p["name"] for p in items.values() if p.get("type") == "function_call")),
            "reasoning": sum(p.get("type") == "reasoning" for p in items.values()),
            "purposes": dict(Counter(r["purpose"] for r in requests)),
            "notes": sum(1 for path in (run / "notes").iterdir() if not path.name.startswith(".")),
        },
        "fps": TICKS_PER_SECOND,
        "videos": copy_media(run, items, out),
        "steps": steps,
    }

    # The data goes in a script file, because a page opened from disk cannot fetch a JSON file
    (out / "data.js").write_text("window.EPISODE = " + json.dumps(data) + ";\n")
    shutil.copy2(Path(__file__).with_name("viewer_example.html"), out / "index.html")
    logger.info("Wrote %d steps to %s", len(steps), out / "index.html")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description="Build a step-by-step viewer for one game-harness RoboCasa episode.")
    parser.add_argument("run_dir", type=Path, help="run folder, which holds codex.json")
    parser.add_argument("--out", type=Path, help="viewer folder (default: runs/<task>-seed-<seed>-<run id>)")
    args = parser.parse_args()
    run_dir = args.run_dir.expanduser().resolve()
    episode = json.loads((run_dir / "robocasa365/episode.json").read_text())
    name = f"{episode['task']}-seed-{episode['seed']}-{run_dir.name}"
    build(run_dir, args.out or Path(__file__).with_name("runs") / name)
