"""Offline counterfactual receipt for a fictional agent backlog."""
import argparse
import json
from pathlib import Path


def _strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _fields(obj, keys, name):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError(f"{name}: expected fields {', '.join(keys)}")


def _integer(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(f"{name}: expected a nonnegative integer")


def compare(document):
    _fields(document, ("active_lanes", "baseline", "proposal", "tasks"), "input")
    active = document["active_lanes"]
    _integer(active, "active_lanes")
    tasks = document["tasks"]
    if not isinstance(tasks, list):
        raise ValueError("tasks: expected an array")
    by_id = {}
    for task in tasks:
        _fields(task, ("id", "priority", "state"), "task")
        key = task["id"]
        if not isinstance(key, str) or not key.strip() or key != key.strip() or key in by_id:
            raise ValueError("task: expected a unique nonblank id without outer spaces")
        _integer(task["priority"], "priority")
        if task["state"] not in ("ready", "waiting_review", "dependency_pending"):
            raise ValueError("task: unsupported state")
        by_id[key] = task
    ordered = sorted(tasks, key=lambda row: (-row["priority"], row["id"]))
    views = {}
    for label in ("baseline", "proposal"):
        limits = document[label]
        _fields(limits, ("max_lanes", "max_starts"), label)
        capacity, max_starts = limits["max_lanes"], limits["max_starts"]
        _integer(capacity, "max_lanes")
        _integer(max_starts, "max_starts")
        free = max(0, capacity - active)
        selected = []
        decisions = {}
        for task in ordered:
            key = task["id"]
            if task["state"] != "ready":
                decisions[key] = task["state"]
            elif len(selected) >= free:
                decisions[key] = "lane_capacity"
            elif len(selected) >= max_starts:
                decisions[key] = "start_budget"
            else:
                selected.append(key)
                decisions[key] = "would_start"
        views[label] = {
            "available_lanes": free,
            "over_capacity": max(0, active - capacity),
            "selected": selected,
            "decisions": decisions,
        }
    b, p = views["baseline"], views["proposal"]
    views["diff"] = {
        "newly_selected": [key for key in p["selected"] if key not in b["selected"]],
        "no_longer_selected": [key for key in b["selected"] if key not in p["selected"]],
        "changed_reasons": [
            {"id": key, "baseline": b["decisions"][key], "proposal": p["decisions"][key]}
            for key in b["decisions"]
            if b["decisions"][key] != p["decisions"][key]
        ],
    }
    return views


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    try:
        result = compare(json.loads(args.fixture.read_text(encoding="utf-8"),
                                    object_pairs_hook=_strict_object))
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        parser.exit(2, f"Invalid fixture: {exc}\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
