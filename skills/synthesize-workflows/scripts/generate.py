"""Emit runnable draft skills directly from a training dataset."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from simulate import optimize, validate


def words(name):
    return " ".join(re.findall("[a-z0-9]+", name.lower()))


def generate(data):
    fit = optimize(data)
    plan = fit["plan"]
    usage = Counter(t for group in plan["groups"].values() for t in group["tools"])
    groups = {}
    for index, (key, group) in enumerate(plan["groups"].items(), 1):
        tools = group["tools"]
        # Prefer distinctive operations over helpers shared by several workflows.
        ranked = sorted(tools, key=lambda t: (usage[t], -fit["frequency"].get(t, 0), t))
        labels = [words(t) for t in ranked]
        fallback = key.endswith("-other")
        topic = words(key) if fallback else labels[0]
        slug = "-".join(topic.split())[:48].strip("-") or "workflow"
        name = f"{slug}-{index}"
        description = "Other operations for " + words(key[:-6]) if fallback else "Use for " + ", ".join(labels[:5])
        instructions = (
            "Available operations include "
            + ", ".join(labels[:12])
            + ". Use only the operations required by the request."
        )
        groups[name] = {"tools": tools, "description": description[:512], "instructions": instructions}
    draft = {"always": plan["always"], "groups": groups}
    validate(data, draft)
    return draft


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dataset", type=Path)
    args = p.parse_args()
    print(json.dumps(generate(json.loads(args.dataset.read_text())), indent=2))
