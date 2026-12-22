"""Small deterministic, dependency-free oracle for persistent MCP tool disclosure."""

import argparse
import json
import math
from collections import Counter
from itertools import combinations
from pathlib import Path


def baskets(tasks):
    counts = Counter()
    pairs = Counter()
    for task in tasks:
        names = sorted(set(task["tools"]))
        counts.update(names)
        pairs.update(combinations(names, 2))
    return {
        "frequency": dict(counts.most_common()),
        "pairs": [
            {
                "tools": [a, b],
                "count": n,
                "support": n / len(tasks),
                "lift": n * len(tasks) / (counts[a] * counts[b]),
                "p_b_given_a": n / counts[a],
                "p_a_given_b": n / counts[b],
            }
            for (a, b), n in pairs.most_common()
        ],
    }


def validate(data, plan):
    rates = data["rates"]
    if plan.get("warm_base_fraction", 0) != 0:
        raise ValueError("Only cold starts are supported")
    if any(not math.isfinite(rates[k]) or rates[k] < 0 for k in ("input", "output", "cached")):
        raise ValueError("Expected nonnegative finite token rates")
    overhead = [data.get("reader", 180), data.get("read_output", 40)]
    for g in plan["groups"].values():
        overhead.extend([g.get("body", 80), g.get("notice", 32)])
    if any(type(x) is not int or x < 0 for x in overhead):
        raise ValueError("Expected nonnegative integer overhead")
    tools = set(data["tools"])
    if not tools or any(type(size) is not int or size <= 0 for size in data["tools"].values()):
        raise ValueError("Provide positive schema token counts")
    if not data["tasks"] or len({t["id"] for t in data["tasks"]}) != len(data["tasks"]):
        raise ValueError("Expected distinct, nonempty tasks")
    for t in data["tasks"]:
        if type(t["turns"]) is not int or t["turns"] < 1 or not set(t["tools"]) <= tools:
            raise ValueError(f"Bad trace {t['id']}")
    top = set(plan["always"])
    if len(top) != len(plan["always"]) or not set(data.get("always", [])) <= top:
        raise ValueError("Required top-level tools missing")
    seen = top.copy()
    for name, g in plan["groups"].items():
        members = set(g["tools"])
        if not members or members & top or len(members) != len(g["tools"]):
            raise ValueError(f"Invalid members in {name}")
        seen.update(members)
    if seen != tools:
        raise ValueError(f"Catalog mismatch {sorted(seen ^ tools)}")


def simulate(data, plan):
    validate(data, plan)
    sizes = data["tools"]
    top = set(plan["always"])
    groups = plan["groups"]
    members = {k: set(g["tools"]) for k, g in groups.items()}
    rates = data["rates"]

    def size(names):
        return sum(sizes[n] for n in names)

    # Prices per million. Only variable disclosure overhead is modeled.
    base = size(top) + sum(g.get("notice", 32) for g in groups.values())
    if groups:
        base += data.get("reader", 180)

    def replay(task):
        needed = set(task["tools"]) - top
        turns = task["turns"]

        def price(selected, visible):
            body = sum(groups[k].get("body", 80) for k in selected)
            extra = len(selected) * data.get("read_output", 40)
            fresh = base + size(visible) + body + extra
            cached = base * (turns - 1 + bool(selected)) + (size(visible) + body + extra) * (turns - 1)
            return (fresh * rates["input"] + cached * rates["cached"] + extra * rates["output"]) / 1e6

        # Branch only on groups covering the next missing tool. All costs are monotone.
        best = (float("inf"), ())
        visited = set()

        def visit(selected, visible):
            nonlocal best
            if selected in visited:
                return
            visited.add(selected)
            if len(visited) > 50000:
                raise ValueError("Too many overlapping covers for the reference simulator")
            cost = price(selected, visible)
            left = needed - visible
            if not left:
                best = min(best, (cost, tuple(sorted(selected))))
                return
            if cost >= best[0]:
                return
            tool = min(left)
            for name in sorted(members):
                if tool in members[name]:
                    visit(selected | {name}, visible | members[name])

        visit(frozenset(), set())
        return {"id": task["id"], "usd": best[0], "reads": list(best[1])}

    rows = [replay(task) for task in data["tasks"]]
    return {"usd": sum(row["usd"] for row in rows), "tasks": rows}


def layout(top, groups):
    return {
        "always": sorted(top),
        "groups": {name: {"tools": sorted(values)} for name, values in sorted(groups.items()) if values},
    }


def sharing_moves(tasks, top, groups, observed, pinned):
    """Try a helper in multiple workflows, including demotion of a previous promotion."""
    for tool in sorted(observed - pinned):
        targets = set()
        for task in tasks:
            if tool in task["tools"]:
                peers = set(task["tools"]) - {tool}
                targets.update(k for k, v in groups.items() if v & peers)
        existing = {k for k, v in groups.items() if tool in v}
        for dest in sorted(targets - existing):
            if existing:
                yield (f"share {tool} with {dest}", top, {**groups, dest: groups[dest] | {tool}})
        # Evaluate the whole change at once when a singleton or global promotion
        # would otherwise have to survive an expensive intermediate move.
        if len(targets) > 1 and targets != existing:
            changed = {k: v | {tool} if k in targets else v - {tool} for k, v in groups.items()}
            yield ("distribute " + tool, top - {tool}, changed)
        if len(existing) > 1:
            for src in sorted(existing):
                yield (f"unshare {tool} from {src}", top, {**groups, src: groups[src] - {tool}})


def optimize(data, *, partition_only=False):
    """Generate seeds from observed baskets. Greedily accept only lower-cost changes."""
    validate(data, layout(data["tools"], {}))
    tasks = data["tasks"]
    stats = baskets(tasks)
    top = set(data.get("always", []))
    other = set(data["tools"]) - top
    observed = set(stats["frequency"]) - top

    def bucket(tools):
        result = {}
        for t in sorted(tools):
            result.setdefault(t.split("__")[0].replace("_", "-") + "-other", set()).add(t)
        return result

    app = layout(top, bucket(other))
    flat = layout(data["tools"], {})
    groups = bucket(other - observed)
    for i, t in enumerate(sorted(observed)):
        groups[f"flow-{i:03}"] = {t}

    def score(p):
        return simulate(data, p)["usd"]

    history = []
    current = score(layout(top, groups))
    history.append({"move": "singletons", "usd": current})
    while True:
        candidates = []
        for name, values in sorted(groups.items()):
            if name.startswith("flow-"):
                for t in sorted(values):
                    candidates.append(("promote " + t, top | {t}, {k: v - {t} for k, v in groups.items()}))
        # Restrict pair search to workflows co-observed in at least one basket.
        links = set()
        for task in tasks:
            keys = sorted(k for k, v in groups.items() if k.startswith("flow-") and v.intersection(task["tools"]))
            links.update(combinations(keys, 2))
        for a, b in sorted(links):
            merged = groups.copy()
            merged[a] = merged[a] | merged.pop(b)
            candidates.append(("merge " + a + " " + b, top, merged))
        winner = None
        for action, new_top, new_groups in candidates:
            plan = layout(new_top, new_groups)
            value = score(plan)
            if value < current - 1e-12:
                current = value
                winner = action, new_top, new_groups
        if not winner:
            break
        action, top, groups = winner
        groups = {k: v for k, v in groups.items() if v}
        history.append({"move": action, "usd": current})
    if not partition_only:
        while True:
            winner = None
            for move, new_top, new_groups in sharing_moves(tasks, top, groups, observed, set(data.get("always", []))):
                value = score(layout(new_top, new_groups))
                if value < current - 1e-12:
                    winner = move, new_top, new_groups
                    current = value
            if not winner:
                break
            move, top, groups = winner
            groups = {k: v for k, v in groups.items() if v}
            history.append({"move": move, "usd": current})
    candidates = {"candidate": layout(top, groups), "app": app, "flat": flat}
    results = {k: simulate(data, p) for k, p in candidates.items()}
    key = min(results, key=lambda k: results[k]["usd"])
    return {"plan": candidates[key], "selected": key, "oracle": results, "moves": history, **stats}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--partition-only", action="store_true", help="Reproduce the original disjoint seed")
    args = parser.parse_args()
    data = json.loads(args.dataset.read_text())
    result = (
        simulate(data, json.loads(args.plan.read_text()))
        if args.plan
        else optimize(data, partition_only=args.partition_only)
    )
    print(json.dumps(result, indent=2, allow_nan=False))
